import { realpathSync } from 'node:fs';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
const pacote = createRequire(realpathSync(process.argv[2]));
const carregar = nome => import(pathToFileURL(pacote.resolve('@deepseek-ai/'+nome)).href);
const {LocalSubprocessRuntime} = await carregar('dsh-subprocess-local');
const {LocalBashExecutor} = await carregar('dsh-bash-local');
const {apply} = await carregar('dsh-tool-bash');
let bash;
const encerrar = [];
const ctx = {
  reflect:{provide:(k,v)=>{ctx[k]=v}},
  effect:fn=>encerrar.push(fn()),
  logger:{debug:()=>{},warn:console.warn,error:console.error},
  shellEnv:{collect:()=>({})},
  systemPrompt:{section:()=>{},getSectionOrder:()=>0},
  tools:{register:tool=>{bash=tool}}
};
new LocalSubprocessRuntime(ctx);
const valor = x=>({get:()=>x});
new LocalBashExecutor(ctx,{
  cwd:valor(process.cwd()),timeoutMs:valor(30000),maxTimeoutMs:valor(600000),
  maxOutputBytes:valor(64000),maxSpillBytes:valor(1000000),graceMs:valor(1000)
});
apply(ctx,{enableRunInBackground:false});
async function rodar(command){
  const args={command,description:"Consultar o lote de teste"};
  const r=await bash.execute(args,{signal:new AbortController().signal});
  if(r.stderr.text || r.exitCode!==0 || r.stdout.truncated || r.stderr.truncated || r.timedOut || r.signal)
    throw new Error('Leitura incompleta em '+command+' '+(r.stderr.text||'').slice(0,180));
  return bash.output.render(args,r)[0].text;
}
// O chamador prepara um diretório descartável com os dados sintéticos.
// O protocolo aceita somente estes comandos fixos.
const comandos = {
  nomes: "python3 -B contexto.py nomes lote",
  bruto: "ls -la lote",
  simples: "ls -1A lote",
  resumo: "rtk ls -la lote",
  conferir: "python3 -B contexto.py conferir lote",
  documento: "cat politica.txt",
  busca: "grep -inF -C 2 lote-47 politica.txt",
  trechos: "python3 -B contexto.py trechos politica.txt lote-47",
  fluxo: "cat estados.jsonl",
  consecutivos: "uniq estados.jsonl",
  colunas: "awk 'ultimo[$NF] != $0 {ultimo[$NF]=$0; print}' estados.jsonl",
  eventos: "python3 -B contexto.py eventos < estados.jsonl",
  compacto: "python3 -B contexto.py eventos --compacto < estados.jsonl",
  invertido: "cat invertido.jsonl",
  teste_colunas: "awk 'ultimo[$NF] != $0 {ultimo[$NF]=$0; print}' invertido.jsonl",
  teste_compacto: "python3 -B contexto.py eventos --compacto < invertido.jsonl"
};
try {
  const dados={};
  for(const [nome,comando] of Object.entries(comandos)){
    dados[nome]={comando,texto:await rodar(comando)};
    if(nome==="resumo"){
      const aviso=dados.resumo.texto.match(/\[\+25 hidden: rtk recall ([0-9a-f]{8,64})\]\s*$/);
      if(!aviso)throw new Error("O RTK não devolveu o corte esperado na amostra.");
      dados.complemento={comando:"rtk recall <ID>",texto:await rodar("rtk recall "+aviso[1])};
    }
  }
  process.stdout.write(JSON.stringify({node:process.version,dados}));
} finally {for(const fn of encerrar.reverse())await fn()}
