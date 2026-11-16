# APOKET — Pacote consolidado de frontend e integração da Lupa

**Data:** 16/11/2026. **Base:** ZIP atualizado `apoket-global-solution-2026-main(1).zip` + frontend React da etapa 4 de Talles.

## Escopo do pacote

- **Preservado do ZIP atualizado:** scripts Python do ETL, migrações SQL, dados amostrais, notebooks, relatório de fechamento ETL, modelos e relatórios de ML v2, testes e documentação existente do grupo. Nenhuma implementação desses módulos foi sobrescrita.
- **Adicionado:** `frontend/` completo com navegação, painel demográfico/comercial, mapa territorial Leaflet, filtros e camada de acesso setorial, comparação de distritos, Espaço do Morador, interface de conversa Lupa, serviços auxiliares, dados demonstrativos gerados dos CSVs e testes Node.
- **Lupa no frontend:** botão flutuante, página dedicada, contexto de distrito/categoria, perguntas sugeridas, histórico durante a sessão, tratamento de erro/timeout e modo demonstração identificado. Interface aprovada pelo integrante em sete testes manuais, relatados no chat.
- **Morador no frontend:** formulário com validação e registro em `localStorage` apenas no modo demonstração. Testes de unidade aprovados; validação manual ainda não reportada pelo integrante.

## Verificação do conteúdo recebido

A versão-base enviada **não traz o backend executável do Kevin**: o diretório `src/citizentech/agent/` contém apenas `.gitkeep`; não foi encontrado endpoint de conversa implementado em arquivos Python. `docs/agente-lupa.md` descreve diretrizes e estruturas a documentar, não a API funcionando. Consequentemente, **não foi possível integrar a IA real nem validar respostas generativas** com esse ZIP. Isso não impede que o grupo tenha a implementação em outra branch ou pasta não incluída.

Também não foram ligados ao frontend os resultados dos modelos ML v2: os arquivos existem no pacote mas a interface ainda utiliza os dados de amostra/contratos descritivos. Não anunciar o gráfico de oferta como score preditivo de oportunidade.

## Como executar no Windows

```powershell
cd frontend
npm.cmd install
npm.cmd test
npm.cmd run build
npm.cmd run dev
```

O desenvolvimento usa o endereço mostrado pelo Vite (em geral `http://127.0.0.1:5173`). A rede é necessária no primeiro `npm.cmd install` e para carregar tiles do mapa do OpenStreetMap.

## Como integrar o serviço real do Kevin

1. Kevin disponibiliza **o código do backend**, comando de inicialização, dependências e o endpoint de POST (ainda ausentes do ZIP recebido).
2. Alinhar o contrato de entrada e saída abaixo com o backend. A URL `http://127.0.0.1:8000/api/lupa/chat` é **exemplo**, não endpoint confirmado.
3. Criar arquivo local `frontend/.env.local` (não deve ser versionado):

   ```env
   VITE_LUPA_API_URL=http://127.0.0.1:8000/api/lupa/chat
   ```

4. Iniciar a API e reiniciar o Vite. O backend precisa permitir CORS estritamente para a origem de desenvolvimento, se estiver em host/porta diferente. As credenciais de IA permanecem **somente no servidor**, jamais em variáveis `VITE_*`.
5. Consultar e ajustar, se necessário, **somente** `frontend/src/services/lupa.js` para mapear um contrato diferente do abaixo. Isso preserva `LupaChat.jsx`, `useLupaChat.js` e as outras páginas.
6. Validar respostas reais, HTTP 4xx/5xx, JSON inválido, indisponibilidade, timeout (12 segundos), retry, limites de contexto, isolamento entre usuários, menções a fontes e ausência de garantias de lucro.

### Entrada enviada pelo frontend (exemplo de estrutura)

```json
{
  "message": "Qual a oferta de farmácias em Itaquera?",
  "audience": "empreendedor",
  "context": {
    "territory_id": "355030837",
    "territory_name": "Itaquera",
    "municipality": "São Paulo",
    "business_category": "pharmacy",
    "dataset_version": "v0",
    "is_sample": true
  },
  "source_indicators": {
    "population": null,
    "overture_count_confidence_075": null,
    "overture_per_10000": null,
    "osm_count": null
  },
  "warnings": ["Indicadores demonstrativos; fontes distintas; oferta não implica demanda."]
}
```

Valores `null` acima representam apenas um **exemplo de esquema**; os valores da interface são preenchidos a partir da amostra de dados. A função que produz a estrutura efetiva é `buildLupaPayload()` em `frontend/src/services/lupa.js`.

### Resposta mínima esperada da API

```json
{
  "status": "ok",
  "message": "Resposta do serviço, fundamentada nos indicadores disponíveis.",
  "warnings": ["Este resultado não prevê retorno financeiro."],
  "audience": "empreendedor",
  "context": {},
  "source_indicators": {}
}
```

`status: error` ou `unavailable` ativa mensagem de erro na interface; a UI **não** troca silenciosamente para texto programado quando uma API real falha. Mudanças no contrato devem ser combinadas antes do merge.

## Registro da situação para a equipe

| Tarefa | Situação nesta entrega |
| --- | --- |
| T01 Navegação | Implementada e testada manualmente |
| T02 Interface React/dashboard | Implementada e testada manualmente |
| T03 Mapa, filtros, camada setorial | 17/17 testes manuais informados pelo integrante; geometria distrital oficial externa pendente |
| T04 Comparação empreendedor | 5/5 testes manuais informados; ranking de oportunidade do JV não integrado |
| T05 Participação do morador | Implementada; testes unitários, mas sem validação manual reportada |
| T06 Lupa | Interface 7/7 testes manuais informados; **IA do Kevin não incluída no ZIP fornecido** |
| T07 Refinamento final | Parcial; faltam validação responsiva, QA de integração e testes da versão da equipe |

## Como publicar sem apagar o trabalho da equipe

Abrir uma branch no repositório principal, comparar com `main` antes de copiar e enviar um Pull Request. **Não** forçar push de main, não versionar `node_modules/`, `dist/`, `.env.local` ou credenciais. Como este pacote foi gerado a partir de uma extração ZIP, ele não contém histórico `.git`; os commits deverão ser feitos no clone Git do grupo.

Caso a API do Kevin esteja em uma branch ainda não incorporada à `main`, integrar essa branch separadamente antes do teste de ponta a ponta.
