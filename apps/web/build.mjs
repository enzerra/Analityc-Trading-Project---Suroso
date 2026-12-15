import { build } from 'esbuild';

await build({
  entryPoints: ['auth/email.js', 'auth/wallet.js'],
  bundle: true, minify: true, format: 'esm', platform: 'browser',
  legalComments: 'inline', target: 'es2022',
  outdir: 'dist/assets', logLevel: 'info'
});
