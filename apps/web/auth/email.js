import Privy from '@privy-io/js-sdk-core';

// The browser only needs the Privy token during the server exchange.
export async function emailClient(appId) {
  const memory = new Map();
  const privy = new Privy({ appId, storage: {
    get: key => memory.get(key),
    put: (key, value) => { memory.set(key, value); },
    del: key => { memory.delete(key); },
    getKeys: () => [...memory.keys()]
  }});
  await privy.initialize();
  return {
    async send(email) {
      const result = await privy.auth.email.sendCode(email);
      if (!result.success) throw Error('Email unavailable');
    },
    async verify(email, code) {
      await privy.auth.email.loginWithCode(email, code);
      const token = await privy.getAccessToken();
      if (!token) throw Error('Invalid access token');
      return token;
    }
  };
}
