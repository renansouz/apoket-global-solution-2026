import { useCallback, useEffect, useRef, useState } from 'react';
import { LUPA_MODE, requestLupaReply } from '../services/lupa.js';

const INITIAL_MESSAGE = {
  role: 'assistant',
  text: LUPA_MODE === 'demo'
    ? 'Olá! Sou a Lupa, do APOKET. Posso ajudar a interpretar os indicadores da região selecionada. Nesta demonstração, minhas respostas são programadas; a IA do Kevin ainda não está conectada.'
    : 'Olá! Sou a Lupa, do APOKET. Vou enviar os indicadores selecionados ao serviço configurado para interpretar os dados. As recomendações dependem da qualidade das fontes.',
  status: 'demo',
};

export function useLupaChat(district, category) {
  const [messages, setMessages] = useState([INITIAL_MESSAGE]);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  const [retryPayload, setRetryPayload] = useState(null);
  const [lastStatus, setLastStatus] = useState('idle');
  const activeController = useRef(null);
  const busy = useRef(false);

  useEffect(() => () => { activeController.current?.abort(); }, []);

  const run = useCallback(async (payload, addUserMessage) => {
    if (busy.current) return;
    const {text,district:sentDistrict,category:sentCategory} = payload;
    if (!text?.trim()) return;
    busy.current = true;
    setSending(true);
    setError('');
    setLastStatus('investigando');
    setRetryPayload(null);
    if (addUserMessage) setMessages(curr => [...curr, {role:'user',text:text.trim()}]);
    const controller = new AbortController();
    activeController.current = controller;
    const timeout = setTimeout(() => controller.abort(), 12000);
    try {
      const result = await requestLupaReply(text.trim(), sentDistrict, sentCategory, {signal:controller.signal});
      setMessages(curr => [...curr, {role:'assistant',text:result.message,warnings:result.warnings,status:result.status}]);
      setLastStatus(result.warnings?.length > 1 ? 'atencao' : 'explicacao');
    } catch (e) {
      const message = e?.name === 'AbortError' ? 'O serviço demorou mais de 12 segundos para responder. Tente novamente.' : (e?.message || 'Erro desconhecido ao consultar a Lupa.');
      setError(message);
      setRetryPayload(payload);
      setLastStatus('atencao');
    } finally {
      clearTimeout(timeout);
      activeController.current = null;
      busy.current = false;
      setSending(false);
    }
  }, []);

  const send = useCallback((text) => run({text,district,category},true),[run,district,category]);
  const retry = useCallback(() => { if (retryPayload) run(retryPayload,false); },[run,retryPayload]);
  const reset = useCallback(() => {
    activeController.current?.abort();
    // Não limpar durante uma requisição: evita inserir resposta órfã após o reset.
    if (busy.current) return;
    setMessages([INITIAL_MESSAGE]);
    setError('');
    setRetryPayload(null);
    setLastStatus('idle');
  },[]);

  return {messages,sending,error,send,retry,reset,lastStatus,mode:LUPA_MODE};
}
