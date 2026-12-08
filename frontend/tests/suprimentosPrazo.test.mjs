import test from 'node:test';
import assert from 'node:assert/strict';
import { formatPrazo } from '../src/pages/gestao/suprimentosPrazo.js';

test('prazo usa dias civis e não frações de hora',()=>{
 const agora=new Date('2026-10-27T16:00:00Z');
 assert.equal(formatPrazo('2026-10-27',agora).label,'Vence hoje');
 assert.equal(formatPrazo('2026-10-28',agora).label,'1 dia restante');
 assert.equal(formatPrazo('2026-10-30',agora).label,'3 dias restantes');
 assert.equal(formatPrazo('2026-10-26',agora).label,'Atrasado há 1 dia');
 assert.equal(formatPrazo('2026-10-24',agora).label,'Atrasado há 3 dias');
});
test('virada do dia respeita São Paulo e mês bissexto',()=>{
 assert.equal(formatPrazo('2026-10-27',new Date('2026-10-28T01:00:00Z')).label,'Vence hoje');
 assert.equal(formatPrazo('2024-03-01',new Date('2024-02-28T15:00:00Z')).label,'2 dias restantes');
 assert.equal(formatPrazo(null).label,'Sem prazo');
});
