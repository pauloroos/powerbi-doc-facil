# AGENTS.md

## Learned User Preferences

- Respostas do assistente em **português do Brasil (pt-BR)** para este projeto — não usar português de Portugal (ex.: tela/arquivo/usuário, não ecrã/ficheiro/utilizador).
- Em telas densas (em especial Configurações), preferir uma única coluna de rolagem com todo o conteúdo no mesmo fluxo; não usar cabeçalho fixo ou sticky que parta a página, reduza a área útil ou piore a responsividade — houve reversões explícitas após tentativas com cabeçalho fixo.
- Textos introdutórios, seções e títulos em modais ou páginas devem usar a largura útil alinhada ao restante layout (evitar `max-width` estreito só no parágrafo quando os cartões ou a tela já são largos, para o texto não quebrar antes do espaço disponível).

## Learned Workspace Facts

- App desktop: shell Electron em `aplicacao/frontend`; API local em Python (FastAPI), empacotada com PyInstaller como `Power-BI-Doc-Facil-API.exe`; instalador Windows com Inno Setup em `aplicacao/installer/`.
- Dados do usuário da API empacotada (configuração, histórico, etc.) ficam em `%LOCALAPPDATA%\PowerBI-Doc-Facil\`, não na pasta de instalação junto ao executável.
- Em modo desenvolvimento (`npm run electron:dev` / executar o binário `electron` de `node_modules`), o Gerenciador de Tarefas do Windows pode mostrar o processo como «Electron» com ícone genérico; no executável instalado gerado pelo electron-builder, o nome e o ícone devem refletir o produto configurado no build.
