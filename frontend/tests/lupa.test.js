import test from 'node:test';
import assert from 'node:assert/strict';
import { buildLupaPayload, demoLupaReply, parseLupaResponse } from '../src/services/lupa.js';
const district={district_code:'355030837',district_name:'Itaquera',population:210960,pharmacy_count_ov75:31,pharmacy_count_osm:1,pharmacy_per_10k_ov75:1.4694,gym_count_ov75:39,gym_count_osm:1,gym_per_10k_ov75:1.8486};

test('envia contexto geográfico e indicadores com as duas fontes separadas',()=>{
 const payload=buildLupaPayload('Qual oferta?',district,'pharmacy');
 assert.equal(payload.context.territory_id,'355030837');
 assert.equal(payload.context.business_category,'pharmacy');
 assert.equal(payload.source_indicators.overture_count_confidence_075,31);
 assert.equal(payload.source_indicators.osm_count,1);
 assert.equal(payload.context.is_sample,true);
});
test('rejeita pergunta vazia',()=>assert.throws(()=>buildLupaPayload('  ',district,'pharmacy')));
test('demo não inventa ranking/garantia',()=>{
 const r=demoLupaReply('Onde devo abrir a farmácia?',district,'pharmacy');
 assert.equal(r.status,'demo');
 assert.match(r.message,/JV/);
});
test('contrato da API aceita resposta válida',()=>{
 const data=parseLupaResponse({status:'ok',message:'Dados verificados',warnings:['Amostra']});
 assert.equal(data.message,'Dados verificados');
 assert.equal(data.warnings.length,1);
});
test('contrato rejeita resposta inválida ou indisponível',()=>{
 assert.throws(()=>parseLupaResponse({status:'ok'}));
 assert.throws(()=>parseLupaResponse({status:'unavailable',message:'Sem serviço'}));
});
