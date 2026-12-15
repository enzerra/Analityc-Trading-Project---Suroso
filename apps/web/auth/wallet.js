import { createConfig, connect, getConnection, injected, signMessage } from '@wagmi/core';
import { mainnet } from 'viem/chains';
import { http, bytesToHex, stringToBytes } from 'viem';
import { base58 } from '@scure/base';
import { getWallets } from '@wallet-standard/app';

// Keep an existing Wallet Standard identity when a wallet supports multiple chains.
export async function signerFor(name) {
  if (name !== 'Phantom' && name !== 'MetaMask') return null;
  const providers = getWallets().get().filter(w => w.name === name);
  if (name === 'Phantom') {
    // Use Phantom's own provider when an extension exposes both interfaces.
    const direct = window.phantom?.solana;
    if (direct?.isPhantom && direct.connect && direct.signMessage)
      return challenge => solana({legacy:direct},challenge);
    const native = providers.find(w => w.features['solana:signIn']?.signIn);
    if (native) return challenge => signIn(native.features['solana:signIn'], challenge);
  }
  const wallet = providers.find(w =>
    w.features['standard:connect'] && w.features['solana:signMessage']);
  if (wallet) return challenge => solana(wallet, challenge);
  if (name === 'Phantom') {
    const legacy = window.phantom?.solana || (window.solana?.isPhantom && window.solana);
    if (!legacy?.connect || !legacy.signMessage) return null;
    return challenge => solana({legacy}, challenge);
  }

  // Prefer the announced MetaMask provider over the browser's default wallet.
  const connector = config.connectors.find(c => c.id === 'io.metamask') ||
    config.connectors.find(c => c.id === 'metaMask');
  if (!await connector?.getProvider()) return null;
  return challenge => ethereum(connector, challenge);
}

function walletBytes(value) {
  if (value?.type === 'Buffer') value = value.data;
  if (ArrayBuffer.isView(value)) return new Uint8Array(value.buffer,value.byteOffset,value.byteLength);
  if (value instanceof ArrayBuffer) return new Uint8Array(value);
  if (Array.isArray(value) && value.every(n => Number.isInteger(n) && n>=0 && n<256))
    return Uint8Array.from(value);
  throw Object.assign(Error('Unsupported wallet response'), {code:'WALLET_FORMAT'});
}

function solanaProof(signature) {
  const bytes = typeof signature === 'string' ? base58.decode(signature) : walletBytes(signature);
  if (bytes.length !== 64) throw Object.assign(Error('Invalid signature length'), {code:'WALLET_FORMAT'});
  return {signature:bytesToHex(bytes)};
}

async function signIn(feature, challenge) {
  const {sign_in:input, message} = await challenge({chain:'solana'});
  if (input?.domain !== location.host || input.uri !== location.origin)
    throw Error('Sign-in domain mismatch');
  const response = await feature.signIn(input);
  const proof = Array.isArray(response) ? response[0] : response;
  const address = proof.account.address;
  const expected = message.replace('\n','\n'+address);
  if (new TextDecoder().decode(walletBytes(proof.signedMessage)) !== expected)
    throw Object.assign(Error('Different sign-in message'), {code:'MESSAGE_MISMATCH'});
  return {...solanaProof(proof.signature),address};
}

async function solana(wallet, challenge) {
  if (wallet.legacy) {
    const provider = wallet.legacy;
    const {publicKey} = await provider.connect();
    const address = publicKey.toBase58();
    const {message} = await challenge({chain:'solana',address});
    const proof = await provider.signMessage(stringToBytes(message),'utf8');
    if (proof.publicKey && proof.publicKey.toString() !== address &&
        proof.publicKey.toBase58?.() !== address)
      throw Object.assign(Error('Wallet account changed'), {code:'ACCOUNT_CHANGED'});
    return solanaProof(proof.signature);
  }
  const {accounts} = await wallet.features['standard:connect'].connect();
  const account = accounts.find(a => a.chains.some(c => c.startsWith('solana:')));
  if (!account) throw Error('No account selected');
  const {message} = await challenge({chain:'solana',address:account.address});
  const [proof] = await wallet.features['solana:signMessage'].signMessage({
    account, message: stringToBytes(message)
  });
  return solanaProof(proof.signature);
}

const config = createConfig({
  chains:[mainnet], connectors:[injected({target:'metaMask',shimDisconnect:false})],
  transports:{[mainnet.id]:http()}, storage:null
});

async function ethereum(connector, challenge) {
  const current = getConnection(config);
  if (!current.isConnected || current.connector?.uid !== connector.uid)
    await connect(config, {connector});
  const {address:account,chainId} = getConnection(config);
  if (!account) throw Error('No account selected');
  const {message} = await challenge({chain:'ethereum',address:account,chain_id:chainId});
  return {signature:await signMessage(config,{connector,account,message})};
}
