// Examina conteúdo local versionável. Nunca imprime o valor encontrado.
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(process.argv.find((value) => value.startsWith('--root='))?.slice(7) || process.cwd());
const git = (...args) => execFileSync('git', ['-c', 'safe.directory=' + root.replaceAll('\\', '/'), '-C', root, ...args], { encoding: 'utf8', maxBuffer: 32 * 1024 * 1024, windowsHide: true });
const patterns = [
  ['chave privada', /-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----/],
  ['token GitHub', /\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{50,})\b/],
  ['URI MongoDB autenticada', /mongodb(?:\+srv)?:\/\/[^\s:'"/@]+:[^\s'"@]+@/],
  ['chave Azure Storage', /AccountKey=[A-Za-z0-9+/]{70,}={0,2}/],
  ['token JWT literal', /\beyJ[A-Za-z0-9_-]{15,}\.eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{20,}/],
  ['chave Render', /\brnd_[A-Za-z0-9]{25,}/],
];
let findings = 0;
function inspect(content, location) {
  // Exemplos sem credenciais reais são permitidos; não ignorar o arquivo inteiro.
  content = content.replace(/mongodb(?:\+srv)?:\/\/([^\s:'"/@]+):([^\s'"@]+)@/g, (full, user, password) =>
    /^(?:<[^>]+>|user(?:name)?|usuario|seu_usuario)$/i.test(user) &&
    /^(?:<[^>]+>|pass(?:word)?|senha|sua_senha)$/i.test(password) ? 'MONGODB_PLACEHOLDER' : full);
  for (const [kind, pattern] of patterns) if (pattern.test(content)) {
    console.error(JSON.stringify({ arquivo: location, tipo: kind, acao: 'revisar e rotacionar se real; valor omitido' })); findings++;
  }
}
for (const file of [...new Set(git('ls-files', '-z', '--cached', '--others', '--exclude-standard').split('\0').filter(Boolean))]) {
  if (file.endsWith('secret-scan.cjs')) continue;
  const absolute = path.join(root, file);
  if (!fs.existsSync(absolute) || !fs.statSync(absolute).isFile()) continue;
  if (/(?:^|\/)(?:\.env(?:\..*)?|local\.settings(?:\..*)?\.json)$|\.tfstate(?:\..*)?$|\.tfvars(?:\.json)?$/.test(file) && !/example/.test(file)) {
    console.error(JSON.stringify({ arquivo: file, tipo: 'arquivo sensível versionável' })); findings++;
  }
  if (fs.statSync(absolute).size < 2 * 1024 * 1024) inspect(fs.readFileSync(absolute, 'utf8'), file);
}
if (process.argv.includes('--history')) inspect(git('log', '--all', '-p', '--format=commit:%h'), 'histórico Git (análise adicional)');
console.log(JSON.stringify({ auditoria: 'segredos', arquivos: 'rastreáveis e não ignorados', achados: findings }));
if (findings) process.exitCode = 1;
