import React, { useEffect, useRef, useState } from 'react';
import { ArrowRight, AlertTriangle, ChevronDown, MessageCircle, RotateCcw, Send, Sparkles, X } from 'lucide-react';
import { categories } from '../data/adapter.js';

function Status({ chat }) {
  if(chat.sending) return <span className="lupa-state"><span className="lupa-loading"/> Investigando...</span>;
  if(chat.error || chat.lastStatus==='atencao') return <span className="lupa-state attention">Atenção aos dados</span>;
  if(chat.lastStatus==='explicacao') return <span className="lupa-state">Explicando os dados</span>;
  return <span className="lupa-state">Pronta para explorar</span>;
}

export function LupaChat({chat,district,category,compact=false,onClose}) {
  const [input,setInput] = useState('');
  const endRef = useRef(null);
  useEffect(()=>{endRef.current?.scrollIntoView({block:'end',behavior:'smooth'});},[chat.messages.length,chat.sending,chat.error]);
  const suggestions = [
    'O que significa oferta por 10 mil habitantes?',
    `Fale sobre ${district.district_name}`,
    'Quais são as limitações dos dados?',
    'Onde devo abrir uma farmácia?',
  ];
  function submit(e) { e.preventDefault(); if (!input.trim() || chat.sending) return; chat.send(input.trim()); setInput(''); }
  return <div className={`chat-panel lupa-chat ${compact?'compact':''}`}>
    <div className="chat-header">
      <div className="chat-avatar" aria-hidden="true">L</div>
      <div><strong>Lupa · APOKET</strong><span>{chat.mode==='demo'?'Demonstração — sem IA conectada':'Conectada ao endereço de API configurado'}</span></div>
      <span className="lupa-mode-badge">{chat.mode==='demo'?'DEMO':'API'}</span>
      {onClose && <button type="button" className="lupa-close" onClick={onClose} aria-label="Fechar conversa"><X size={18}/></button>}
    </div>
    <div className="lupa-context-banner">
      <span>CONTEXTO</span><strong>{district.district_name} · {categories.find(c=>c.id===category)?.label}</strong>
    </div>
    <div className="lupa-status-bar" role="status"><Status chat={chat}/></div>
    <div className="chat-messages" aria-live="polite" aria-label="Mensagens com a Lupa">
      {chat.messages.map((m,i)=><div className={`chat-bubble ${m.role}`} key={i}>
        <div className="bubble-name">{m.role==='assistant'?'LUPA':'VOCÊ'}</div>
        <div className="chat-text">{m.text}</div>
        {m.role==='assistant' && m.warnings?.length>0 && <details className="lupa-warnings"><summary>Observações e limitações ({m.warnings.length})</summary><ul>{m.warnings.map((w,j)=><li key={j}>{w}</li>)}</ul></details>}
      </div>)}
      {chat.sending && <div className="chat-bubble assistant lupa-typing"><div className="bubble-name">LUPA</div><span className="lupa-loading"/> Analisando o contexto disponível...</div>}
      {chat.error && <div className="lupa-error" role="alert"><AlertTriangle size={17}/><div><strong>Não foi possível obter a resposta</strong><p>{chat.error}</p><button type="button" onClick={chat.retry} disabled={chat.sending}>Tentar novamente <RotateCcw size={13}/></button></div></div>}
      <div ref={endRef}/>
    </div>
    <div className="chat-suggestions">{suggestions.map(s=><button type="button" key={s} disabled={chat.sending} onClick={()=>chat.send(s)}>{s}</button>)}</div>
    <form className="chat-input" onSubmit={submit}>
      <input aria-label="Pergunta para a Lupa" value={input} disabled={chat.sending} onChange={e=>setInput(e.target.value)} placeholder="Pergunte sobre o território..." maxLength={600}/>
      <button type="submit" disabled={!input.trim() || chat.sending} aria-label="Enviar pergunta"><Send size={17}/></button>
    </form>
    <div className="lupa-chat-footnote"><span>{chat.mode==='demo'?'Respostas programadas · amostra v0':'Indicadores enviados pela API · amostra v0'}</span><button type="button" onClick={chat.reset} disabled={chat.sending}>Limpar conversa</button></div>
  </div>;
}

export function LupaPage({chat,district,category,districts,districtId,setDistrictId,setCategory}) {
  return <div className="content-stack">
    <div className="section-title"><div><span className="eyebrow">ASSISTENTE TERRITORIAL</span><h1>Conheça a Lupa <Sparkles size={23} className="inline-sparkle"/></h1><p>Uma conversa para entender os dados e suas limitações.</p></div></div>
    <div className="lupa-config">
      <label>Região<select value={districtId} onChange={e=>setDistrictId(e.target.value)}>{districts.map(d=><option key={d.id} value={d.id}>{d.name}</option>)}</select></label>
      <label>Categoria<select value={category} onChange={e=>setCategory(e.target.value)}>{categories.map(c=><option key={c.id} value={c.id}>{c.label}</option>)}</select></label>
      <div className="lupa-config-note">Alterar os filtros muda o contexto das próximas mensagens, sem reescrever respostas anteriores.</div>
    </div>
    <div className="lupa-layout">
      <div className="lupa-about">
        <div className="lupa-avatar"><span>L</span><i/></div><h2>Oi! Eu sou a Lupa.</h2>
        <p>Posso explicar os indicadores territoriais e indicar as limitações das fontes. Não prometo sucesso financeiro.</p>
        <div className="lupa-context"><span className="eyebrow muted">CONTEXTO ATUAL</span><strong>{district.district_name}</strong><span>{categories.find(c=>c.id===category)?.label}</span></div>
      </div>
      <LupaChat chat={chat} district={district} category={category}/>
    </div>
    <div className="info-strip">{chat.mode==='demo'?'Modo demonstração: as respostas são programadas com dados da amostra. A integração com o agente do Kevin ainda está pendente.':'Modo API: as respostas vêm do endpoint configurado. Os dados exibidos continuam sendo uma amostra e exigem validação de fonte.'}</div>
  </div>;
}

export function LupaDock({chat,district,category,open,setOpen,onFullPage}) {
  useEffect(()=>{
    if (!open) return;
    const onEscape = e=>{ if (e.key==='Escape') setOpen(false); };
    window.addEventListener('keydown',onEscape);
    return ()=>window.removeEventListener('keydown',onEscape);
  },[open,setOpen]);
  return <div className="lupa-dock">
    {open && <section role="dialog" aria-label="Conversa com a Lupa" className="lupa-dock-panel">
      <LupaChat chat={chat} district={district} category={category} compact onClose={()=>setOpen(false)}/>
      <button type="button" className="lupa-full-page" onClick={onFullPage}>Abrir página completa <ArrowRight size={15}/></button>
    </section>}
    <button type="button" className="lupa-launcher" aria-label={open?'Fechar assistente Lupa':'Abrir assistente Lupa'} aria-expanded={open} onClick={()=>setOpen(curr=>!curr)}>
      {open ? <X size={23}/> : <><span className="lupa-launcher-avatar">L</span><span>Fale com a Lupa</span><MessageCircle size={17}/></>}
    </button>
  </div>;
}
