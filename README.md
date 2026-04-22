# 🏆 World Cup Calendar Sync

Uma aplicação Python que sincroniza automaticamente os jogos da **Copa do Mundo 2026** direto no seu Google Calendar! 

## O que isso faz?

Esta aplicação:

- 📅 **Sincroniza todos os jogos da Copa do Mundo 2026** em um Google Calendar dedicado
- 🇧🇷 **Cria uma agenda separada** apenas para os jogos do Brasil
- ⏰ **Converte horários automaticamente** para o fuso de São Paulo (ou sua preferência)
- 📊 **Mantém informações atualizadas** sobre placar e status dos jogos
- 🔄 **Atualiza apenas o necessário** (sem duplicatas ou atualizações desnecessárias)
- ☁️ **Roda na nuvem** (Google Cloud Run) e sincroniza diariamente via scheduler
- 🤖 **Deploy automático** a cada commit na branch `main`

## Por que usar?

Se você quer acompanhar todos os jogos da Copa 2026 diretamente no seu Google Calendar, sem ter que adicionar manualmente cada evento, este é o projeto certo! A sincronização acontece automaticamente, então seu calendário sempre estará atualizado.

## Como funciona internamente

- Busca dados de jogos de `football-data.org` (fonte confiável de dados sobre futebol)
- Cria ou atualiza eventos no Google Calendar automaticamente
- Mantém um registro para evitar sincronizações duplicadas
- Converte horários e exibe informações de forma legível e organizada

---

## 📧 Contato

[Adicionar informação de contato aqui]
matheus.schebella@gmail.com


