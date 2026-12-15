// Exercise both signing paths with disposable accounts. No wallet, funds or RPC required.
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const { base58 } = require('@scure/base');
const { generatePrivateKey, privateKeyToAccount } = require('viem/accounts');
const { chromium } = require('playwright');

const origin = process.argv[2] || 'http://127.0.0.1:8100';
if (!['127.0.0.1','localhost'].includes(new URL(origin).hostname)) throw Error('Local test only');

async function test(browser, chain, name, discovery = 'standard') {
  const page = await browser.newPage({viewport:{width:390,height:844}, reducedMotion:'reduce'});
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  const evm = privateKeyToAccount(generatePrivateKey());
  const sol = crypto.generateKeyPairSync('ed25519');
  const pubkey = base58.encode(sol.publicKey.export({format:'der',type:'spki'}).subarray(-32));
  await page.exposeFunction('signTestMessage', async bytes => {
    const msg = Buffer.from(bytes);
    assert.ok(msg.toString().startsWith(new URL(origin).host+' wants you to sign in'));
    return chain === 'solana' ? [...crypto.sign(null, msg, sol.privateKey)]
      : evm.signMessage({message:{raw:msg}});
  });
  await page.addInitScript(({pubkey, account, name, discovery}) => {
    const solAccount = {address:pubkey,chains:['solana:mainnet']};
    const wallet = {name, features:{
      'standard:connect':{connect: async () => ({accounts:[solAccount]})},
      'solana:signMessage':{signMessage: async ({message}) => [{
        signature:new Uint8Array(await window.signTestMessage([...message]))
      }]}
    }};
    // A competing provider must never be selected because it registered first.
    if(discovery==='phantom-provider'){
      const publicKey={toBase58:()=>pubkey};
      window.phantom={solana:{
        isPhantom:true,
        connect:async()=>({publicKey}),
        signMessage:async(message,encoding)=>{
          if(encoding!=='utf8')throw Error('Expected a readable login message');
          const signature=await window.signTestMessage([...message]);
          return {publicKey,signature:{type:'Buffer',data:signature}};
        },
      }};
      wallet.features['solana:signIn']={signIn:async()=>{throw Object.assign(Error('Internal error'),{code:-32603})}};
    }
    if(discovery==='siws'){
      wallet.features['standard:connect'].connect=async()=>{throw Error('Native sign-in only')};
      wallet.features['solana:signIn']={version:'1.0.0',signIn:async input=>{
        if(input.domain!==location.host || input.uri!==location.origin)throw Error('Different site');
        const signedMessage = new TextEncoder().encode(
          input.domain+' wants you to sign in with your Solana account:\n'+pubkey+
          '\n\n'+input.statement+'\n\nURI: '+input.uri+'\nVersion: '+input.version+
          '\nChain ID: '+input.chainId+'\nNonce: '+input.nonce+'\nIssued At: '+input.issuedAt+
          '\nExpiration Time: '+input.expirationTime);
        return [{account:solAccount,signedMessage,
          signature:new Uint8Array(await window.signTestMessage([...signedMessage]))}];
      }};
    }
    const other = {name:name==='Phantom'?'MetaMask':'Phantom',features:{
      'standard:connect':{connect:async()=>{throw Error('Wrong wallet');}},
      'solana:signMessage':{signMessage:async()=>{throw Error('Wrong wallet');}}
    }};
    window.addEventListener('wallet-standard:app-ready', event => {
      event.detail.register(other);
      if (['standard','siws','phantom-provider'].includes(discovery)) event.detail.register(wallet);
    });
    const provider = {
      isMetaMask:true,
      on(){},removeListener(){},
      async request({method,params}){
        if (method === 'eth_chainId') return '0x1';
        if (['eth_accounts','eth_requestAccounts'].includes(method)) return [account];
        if (method === 'personal_sign')
          return window.signTestMessage(params[0].slice(2).match(/../g).map(h=>parseInt(h,16)));
        throw Error('Unexpected wallet request '+method);
      }
    };
    if (discovery === 'eip6963') {
      window.ethereum = {isPhantom:true,isMetaMask:true,on(){},removeListener(){},
        request:async()=>{throw Error('Wrong injected provider')}};
      window.addEventListener('eip6963:requestProvider',()=>window.dispatchEvent(
        new CustomEvent('eip6963:announceProvider',{detail:{
          info:{name:'MetaMask',rdns:'io.metamask',uuid:crypto.randomUUID(),icon:'data:image/png;base64,aQ=='},
          provider
        }})));
    } else window.ethereum = provider;
  },{pubkey,account:evm.address,name,discovery});
  await page.goto(origin+'/workspace/?mode=draw');
  await page.click('#chooseWallet');
  let target;
  page.on('request', r => {
    if (r.isNavigationRequest() && new URL(r.url()).pathname === '/workspace/') target=r.url();
  });
  const choices=page.locator('#walletEntry button');
  assert.deepEqual(await choices.allInnerTexts(),['Phantom','MetaMask']);
  await page.waitForFunction(()=>[...document.querySelectorAll('#walletEntry img')].every(i=>i.complete));
  assert.equal(await page.locator('#walletEntry img').count(),2);
  assert.ok(await page.locator('#walletEntry img').evaluateAll(icons=>icons.every(i=>i.naturalWidth>0)));
  await page.getByRole('button',{name,exact:true}).click();
  await page.waitForSelector('#signOut, #accessMessage.error');
  assert.deepEqual(errors,[]);
  if (!await page.isVisible('#signOut')) throw Error(chain+': '+await page.innerText('#accessMessage'));
  assert.equal(new URL(target).search, '?mode=draw');
  const status = await (await page.request.get(origin+'/api/v1/auth/session')).json();
  assert.equal(status.method,chain);
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await page.click('#signOut');
  await page.waitForURL(origin+'/');
  assert.equal((await page.request.get(origin+'/api/v1/coins')).status(),401);
  await page.close();
  console.log('OK',name,discovery,chain,'wallet login, scoped session and logout');
}
// No code is delivered. Let the real SDK read public configuration, then stub OTP transport.
async function email(browser) {
  const page = await browser.newPage({reducedMotion:'reduce'});
  const address = 'browser-test@example.invalid';
  const encode = data => Buffer.from(JSON.stringify(data)).toString('base64url');
  const user = {id:'did:privy:test',linked_accounts:[],mfa_methods:[]};
  const payload = {sub:user.id,iss:'privy.io',sid:'test',iat:Math.floor(Date.now()/1000),exp:Math.floor(Date.now()/1000)+600};
  const token = [encode({alg:'ES256'}),encode(payload),'invalid'].join('.');
  let sent=false, verified=false, exchanged=false;
  await page.route('**/api/v1/passwordless/**', route => {
    const body=route.request().postDataJSON();
    assert.equal(body.email,address);
    if (route.request().url().endsWith('/init')) {
      sent=true;
      return route.fulfill({json:{success:true}});
    }
    assert.equal(body.code,'040506');
    verified=true;
    return route.fulfill({json:{user,token,privy_access_token:token,refresh_token:'dummy',is_new_user:false}});
  });
  await page.route('**/api/v1/auth/privy', route=>{
    assert.equal(route.request().postDataJSON().token,token);
    exchanged=true;
    return route.fulfill({status:401,json:{}});
  });
  await page.goto(origin);
  await page.click('#intro .primary');
  await page.fill('#loginEmail',address);
  await page.click('#emailEntry .loginPrimary');
  await page.waitForSelector('#loginCode:visible, #accessMessage.error');
  assert.ok(sent && await page.isVisible('#loginCode'), 'OTP request failed');
  await page.fill('#loginCode','040506');
  await page.click('#codeEntry .loginPrimary');
  await page.waitForSelector('#accessMessage.error');
  assert.ok(verified && exchanged, 'Privy SDK must pass the access token to Xemem');
  assert.equal(new URL(page.url()).pathname,'/');
  assert.ok(await page.evaluate(t=>!JSON.stringify(localStorage).includes(t),token));
  await page.close();
  console.log('OK Privy SDK email flow with mocked OTP and rejected token');
}
async function judge(browser) {
  const page = await browser.newPage({viewport:{width:390,height:844}, reducedMotion:'reduce'});
  const attempts = [];
  await page.route('**/api/v1/auth/judge', route=>{
    attempts.push(route.request().postDataJSON().code);
    return route.fulfill({status:401,json:{}});
  });
  await page.goto(origin);
  await page.click('#accountAction');
  await page.click('#chooseJudge');
  const field = page.locator('#loginCode');
  const slots = page.locator('#judgeCells span');
  const verify = page.locator('#codeEntry .loginPrimary');
  assert.equal(await slots.count(),6);
  assert.equal(await verify.innerText(),'Verify');
  assert.ok(await verify.isDisabled());
  assert.ok(await field.evaluate(el=>el===document.activeElement));
  await page.keyboard.type('ab!c');
  assert.deepEqual(await slots.allTextContents(),['A','B','C','','','']);
  await page.keyboard.press('Backspace');
  await page.keyboard.type('z 012');
  assert.equal(await field.inputValue(),'ABZ012');
  assert.ok(await verify.isEnabled());
  const third = await slots.nth(2).boundingBox();
  await page.mouse.click(third.x+third.width/2,third.y+third.height/2);
  await page.keyboard.type('c');
  assert.equal(await field.inputValue(),'ABC012');
  await page.keyboard.press('Control+a');
  await page.keyboard.insertText('qwe 123');
  assert.equal(await field.inputValue(),'QWE123');
  assert.equal(attempts.length,0);
  await verify.click();
  await page.waitForSelector('#accessMessage.error');
  assert.deepEqual(attempts,['QWE123']);
  await page.keyboard.type('f');
  assert.equal(await field.inputValue(),'F');
  assert.equal(await page.innerText('#accessMessage'),'');
  await page.click('#accessBack');
  await page.click('#chooseJudge');
  assert.equal((await slots.allTextContents()).join(''),'');
  for (const width of [320,390,1280]) {
    await page.setViewportSize({width,height:740});
    assert.ok(await page.locator('#access').evaluate(d=>d.scrollWidth<=d.clientWidth));
    assert.ok(await slots.evaluateAll(cells=>cells.every(c=>c.offsetTop===cells[0].offsetTop)));
  }
  await page.close();
  console.log('OK judge code entry, replacement, paste, failed verification, retry and narrow screens');
}
(async()=>{
  const browser=await chromium.launch({channel:process.env.BROWSER_CHANNEL||'chrome'});
  try {
    await judge(browser);
    await test(browser,'solana','Phantom','phantom-provider');
    await test(browser,'solana','Phantom','siws');
    await test(browser,'solana','Phantom');
    await test(browser,'solana','MetaMask');
    await test(browser,'ethereum','MetaMask','eip6963');
    await test(browser,'ethereum','MetaMask','injected');
    await email(browser);
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1});
