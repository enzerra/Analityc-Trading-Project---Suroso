(() => {
  const el = id => document.getElementById(id);
  async function auth(path, body) {
    const res = await fetch('/api/v1/auth/' + path, {
      method: body ? 'POST' : 'GET', credentials: 'same-origin', cache: 'no-store',
      headers: body ? {'Content-Type':'application/json'} : {},
      body: body && JSON.stringify(body), signal: AbortSignal.timeout(18000)
    });
    if (!res.ok) throw Object.assign(Error('Access failed'), {status:res.status});
    return res.json();
  }

  const channel = typeof BroadcastChannel === 'function' ? new BroadcastChannel('xm-access') : null;
  async function signOut() {
    try {
      await auth('logout', {});
      channel?.postMessage('logout');
      location.replace('/');
    } catch { alert('Could not log out. Check your connection and try again.'); }
  }
  if (el('signOut')) {
    if (!document.querySelector('meta[name="xemem-user"]')) return;
    el('signOut').hidden = false;
    el('signOut').onclick = signOut;
    if (channel) channel.onmessage = () => location.replace('/');
    window.addEventListener('pageshow', e => { if (e.persisted) location.reload(); });
    return;
  }

  const dialog = el('access'), form = el('accessForm'), email = el('loginEmail');
  const code = el('loginCode'), account = el('accountAction');
  const cells = el('judgeCells');
  const verify = el('codeEntry').querySelector('.loginPrimary');
  const search = new URLSearchParams(location.search);
  let session, client, mode, next = '/workspace/', pending = false;
  const redirect = search.get('login') === '1';
  function safeTarget(value) {
    try {
      const url = new URL(value, location.origin);
      if (url.origin === location.origin && /^\/workspace(?:\/(?:index\.html)?)?$/.test(url.pathname))
        return '/workspace/' + url.search + url.hash;
    } catch {}
    return '/workspace/';
  }
  function message(text, error=false) {
    el('accessMessage').textContent = text;
    el('accessMessage').classList.toggle('error', error);
  }
  async function readSession() {
    session = await auth('session');
    account.hidden = !session.required;
    account.textContent = session.authenticated ? 'Log out' : 'Log in';
    return session;
  }
  // One native field preserves selection, autofill, screen reader and paste behavior.
  function paintCode() {
    if (mode !== 'judge') return;
    const {value,selectionStart:start,selectionEnd:end} = code;
    verify.disabled = value.length !== 6;
    Array.from(cells.children).forEach((cell,index) => {
      cell.textContent = value[index] || '';
      cell.classList.toggle('current', start === end && index === Math.min(start,5));
      cell.classList.toggle('selected', index >= start && index < end);
    });
  }
  code.addEventListener('selectionchange', paintCode);
  code.addEventListener('input', () => {
    if (mode !== 'judge') return;
    const clean = text => text.replace(/[^a-z0-9]/gi,'').toUpperCase().slice(0,6);
    const cursor = clean(code.value.slice(0,code.selectionStart)).length;
    const normalized = clean(code.value);
    if (normalized !== code.value) {
      code.value = normalized;
      code.setSelectionRange(cursor,cursor);
    }
    code.removeAttribute('aria-invalid');
    message('');
    paintCode();
  });
  code.addEventListener('click', event => {
    if (mode !== 'judge' || !event.detail) return;
    const rect = cells.getBoundingClientRect();
    const position = Math.floor(6*(event.clientX-rect.left)/rect.width);
    const index = Math.max(0,Math.min(position,code.value.length,5));
    code.setSelectionRange(index,Math.min(index+1,code.value.length));
    paintCode();
  });
  function show(step) {
    mode = step;
    const otp = step === 'otp', judge = step === 'judge';
    const [title,hint] = {
      email:['Log in to Xemem','Continue to your workspace.'],
      wallet:['Connect wallet','Sign a message to log in. No transaction or gas fees.'],
      judge:['Judge access','Enter your six-character invitation code.'],
      otp:['Check your email','Enter the code sent by Privy to ' + email.value.trim() + '.']
    }[step];
    el('accessTitle').textContent = title;
    el('accessHint').textContent = hint;
    el('accessBack').hidden = step === 'email';
    el('emailEntry').hidden = email.disabled = step !== 'email';
    el('walletEntry').hidden = step !== 'wallet';
    el('codeEntry').hidden = code.disabled = !(otp || judge);
    el('resendEmail').hidden = !otp;
    code.value = '';
    code.removeAttribute('aria-invalid');
    dialog.classList.toggle('judgeAccess',judge);
    cells.hidden = !judge;
    verify.textContent = judge ? 'Verify' : 'Open workspace';
    verify.disabled = false;
    code.autocapitalize = judge ? 'characters' : 'off';
    code.inputMode = otp ? 'numeric' : 'text';
    code.pattern = otp ? '[0-9]{6}' : '[A-Z0-9]{6}';
    code.maxLength = otp ? 6 : 32;
    paintCode();
    code.labels[0].textContent = judge ? 'Judge code' : 'Verification code';
    message('');
    if (!dialog.open) dialog.showModal();
    if (step !== 'wallet') (otp || judge ? code : email).focus();
  }
  function open(target) {
    next = safeTarget(target);
    if (session?.authenticated) return location.assign(next);
    show('email');
  }
  async function perform(task, progress, fallback) {
    if (pending) return;
    pending = form.inert = true;
    el('accessBack').disabled = el('accessClose').disabled = true;
    message(progress);
    try { await task(); }
    catch (err) {
      message(mode === 'wallet' && err.code === 'MESSAGE_MISMATCH' ? 'The signed message differs from the request. Check the domain and try again.' :
        mode === 'wallet' && err.code === 4001 ? 'Wallet request cancelled.' :
        mode === 'wallet' && err.status === 401 ? 'Signature invalid or expired. Request a new sign-in message.' :
        mode === 'wallet' && err.status === 422 ? 'Check the selected wallet account and try again.' :
        err.status === 429 ? 'Too many attempts. Try again in a minute.' :
        err.status === 503 ? 'Login service unavailable. Please try again later.' :
        typeof fallback === 'function' ? fallback(err) : fallback, true);
    } finally {
      pending = form.inert = false;
      el('accessBack').disabled = el('accessClose').disabled = false;
      if (!code.disabled) code.focus();
      if (mode === 'judge' && el('accessMessage').classList.contains('error')) {
        code.setAttribute('aria-invalid','true');
        code.select();
        paintCode();
      }
    }
  }
  async function login(method, body) {
    const result = await auth(method, body);
    if (!result.authenticated) throw Error('Not authenticated');
    channel?.postMessage('login');
    location.assign(next);
  }
  async function sendEmail() {
    if (!session) await readSession();
    if (!client) client = await (await import('/assets/email.js')).emailClient(session.app_id);
    await client.send(email.value.trim());
    show('otp');
  }
  const send = () => perform(sendEmail, 'Sending code…', 'Could not send a code. Check your address and try again.');
  el('resendEmail').onclick = send;
  form.onsubmit = e => {
    e.preventDefault();
    if (mode === 'email') return send();
    if (mode === 'judge') return perform(() => login('judge', {code:code.value}),
      'Checking code…', 'Check the invitation code and try again.');
    if (mode === 'otp') return perform(async () => login('privy', {
      token: await client.verify(email.value.trim(), code.value)
    }), 'Verifying…', 'Code expired or incorrect. Try again or request a new code.');
  };
  el('chooseJudge').onclick = () => show('judge');
  el('chooseWallet').onclick = () => {
    show('wallet');
    el('walletEntry').querySelector('button').focus();
  };
  let walletStep;
  async function challenge(account) {
    walletStep = 'requesting a login message';
    const result = await auth('challenge', account);
    walletStep = 'reading the signed message';
    return result;
  }
  for (const button of el('walletEntry').querySelectorAll('[data-wallet]')) {
    const name = button.dataset.wallet;
    button.onclick = () => perform(async () => {
      walletStep = 'connecting';
      const sdk = await import('/assets/wallet.js?v=phantom2');
      const sign = await sdk.signerFor(name);
      if (!sign) {
        message(`Open Xemem in the ${name} app or install the ${name} browser extension.`);
        return;
      }
      message(`Approve the sign-in message in ${name}…`);
      const proof = await sign(challenge);
      walletStep = 'verifying the signature';
      await login('wallet', proof);
    }, `Looking for ${name}…`, err => {
      const hint = {
        WALLET_FORMAT:'The wallet returned an unreadable signature. Update the extension and retry.',
        ACCOUNT_CHANGED:'The selected account changed. Reconnect with the same account.',
        '-32002':'An approval is already open. Check the wallet window.',
        '-32603':'The wallet reported an internal error. Unlock it and retry.',
        '4100':'The wallet has not granted access to this site.'
      }[err.code];
      const id = Number.isInteger(err.code) ? ` (${err.code})` : '';
      return `${name} stopped while ${walletStep}${id}. ${hint || 'Check the wallet and try again.'}`;
    });
  }
  el('accessClose').onclick = () => dialog.close();
  el('accessBack').onclick = () => show('email');
  dialog.oncancel = event => { if (pending) event.preventDefault(); };
  dialog.onclose = () => { form.reset(); paintCode(); client = null; };
  account.onclick = () => session?.authenticated ? signOut() : open('/workspace/');
  document.addEventListener('click', e => {
    const link = e.target.closest('a[href]');
    if (!link || !new URL(link.href).pathname.startsWith('/workspace') ||
        session?.authenticated || session?.required === false || e.ctrlKey || e.metaKey) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    open(link.href);
  }, true);
  if (channel) channel.onmessage = () => readSession().catch(() => { session = null; });
  addEventListener('pageshow', e => { if (e.persisted) location.reload(); });
  readSession().catch(() => { session = null; });
  if (redirect) {
    const target = safeTarget((search.get('next') || '/workspace/') + location.hash);
    history.replaceState(null, '', '/');
    open(target);
  }
})();
