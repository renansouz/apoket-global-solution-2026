import test from 'node:test';
import assert from 'node:assert/strict';
import { validateFeedback, summarizeFeedback, readLocalFeedback, submitResidentNeed, getResidentSummary, clearLocalResidentNeeds } from '../src/services/feedback.js';
function mockStorage() { const m = new Map(); return { getItem:k=>m.has(k)?m.get(k):null, setItem:(k,v)=>m.set(k,v), removeItem:k=>m.delete(k) }; }
const sample = { district_id:'355030837', business_category:'pharmacy', importance:'alta', comment:'Precisa de uma farmácia' };
test('valida campos essenciais, código distrital e comentário',()=>{
  assert.deepEqual(validateFeedback(sample),sample);
  assert.throws(()=>validateFeedback({...sample,district_id:'invalido'}),/região/);
  assert.throws(()=>validateFeedback({...sample,business_category:'restaurant'}),/categoria/);
  assert.throws(()=>validateFeedback({...sample,comment:'meu email é teste@teste.com'}),/dados pessoais/);
  assert.throws(()=>validateFeedback({...sample,comment:'x'.repeat(301)}),/300/);
});
test('agrega contagens por distrito, categoria e importância',()=>{
  const data=[sample,{...sample,importance:'media'},{...sample,business_category:'gym'}, {...sample,district_id:'355030853'}];
  const result=summarizeFeedback(data);
  assert.equal(result.total,4);
  const first=result.items.find(x=>x.district_id==='355030837'&&x.business_category==='pharmacy');
  assert.deepEqual({total:first.total,alta:first.alta,media:first.media,baixa:first.baixa},{total:2,alta:1,media:1,baixa:0});
});
test('sem API, persiste apenas dados agregáveis no navegador e permite limpar',async()=>{
  const prev=globalThis.localStorage;
  globalThis.localStorage=mockStorage();
  try{
    const result=await submitResidentNeed(sample);
    assert.equal(result.mode,'local');
    const local=readLocalFeedback();
    assert.equal(local.length,1);
    assert.equal('comment' in local[0],false);
    const summary=await getResidentSummary();
    assert.equal(summary.summary.total,1);
    clearLocalResidentNeeds();
    assert.equal(readLocalFeedback().length,0);
  }finally{if(prev===undefined)delete globalThis.localStorage; else globalThis.localStorage=prev;}
});
