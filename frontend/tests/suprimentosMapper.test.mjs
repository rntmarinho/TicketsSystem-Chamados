import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
const code=fs.readFileSync(new URL('../../backend/scripts/n8n_map_e405sol_suprimentos.js',import.meta.url),'utf8');
test('mapper não confunde pedido de venda com OC e aceita decimal com ponto',()=>{
 const input={CODEMP:'1',NUMSOL:'999',SEQSOL:'1',QTDSOL:'2.5',QTDCAN:'0',QTDAPR:'0',NUMPED:'1234',NUMCOT:'0',NUMPCT:'0',SEQISP:'8'};
 const $=(nome)=>({first:()=>({json:{rows:nome==='Agrupar E405SOL'?[input]:[]}})});
 const result=new Function('$',code)($)[0].json.rows[0];
 assert.equal(result.situacao,'Não Cotada');
 assert.equal(result.erp_nao_cotada_ativa,true);
 assert.equal(result.erp_comprada,undefined);
 assert.equal(result.seq_pedido,'8');
 assert.equal(result.empresa,1);
});
