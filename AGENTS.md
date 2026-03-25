# AGENTS.md

## Learned User Preferences

- Respostas do assistente em **português do Brasil (pt-BR)** para este projeto — não usar português de Portugal (ex.: tela/arquivo/usuário, não ecrã/ficheiro/utilizador).
- Em telas densas (em especial Configurações), preferir uma única coluna de rolagem com todo o conteúdo no mesmo fluxo; não usar cabeçalho fixo ou sticky que parta a página, reduza a área útil ou piore a responsividade — se controles se sobrepuserem, ajustar com layout fluido em vez de fixar o cabeçalho; houve reversões explícitas após cabeçalho fixo em Configurações.
- Textos introdutórios, seções e títulos em modais ou páginas devem usar a largura útil alinhada ao restante layout (evitar `max-width` estreito só no parágrafo quando os cartões ou a tela já são largos, para o texto não quebrar antes do espaço disponível).

## Learned Workspace Facts

- App desktop: shell Electron em `aplicacao/frontend`; API local em Python (FastAPI), empacotada com PyInstaller como `Power-BI-Doc-Facil-API.exe`; instalador Windows com Inno Setup em `aplicacao/installer/`.
- Dados do usuário da API empacotada (configuração, histórico, etc.) ficam em `%LOCALAPPDATA%\PowerBI-Doc-Facil\`, não na pasta de instalação junto ao executável.
- Fluxo de desenvolvimento recomendado na raiz do repositório: `.\rodar-local.ps1` (sobe API, Vite e Electron conforme o projeto). Com `npm run electron:dev` ou o binário `electron` de `node_modules`, o Gerenciador de Tarefas do Windows pode mostrar o processo como «Electron» com ícone genérico; no executável instalado gerado pelo electron-builder, o nome e o ícone devem refletir o produto configurado no build.
- Não versionar artefatos de build nem binários pesados: `aplicacao/dist/`, `aplicacao/frontend/dist-electron/`, `aplicacao/output/` e o conteúdo das pastas portáteis de DAX Studio e Graphviz (mantendo só os READMEs versionados); o GitHub rejeita arquivos muito grandes (por exemplo acima de ~100MB) — pode ser necessário reescrever o histórico se algo disso já tiver sido commitado.
- Comandos de documentação que usam `cd /d` e `.bat` sem `.\` são para o CMD; no PowerShell usar `Set-Location`, `.\pasta\script.bat` ou `aplicacao/build_full.ps1`.
- Código da stack web separada do app desktop fica em `stack-web/` (previsto para migração a outro repositório).
- O produto em nuvem associado à tela **Minha Organização** é divulgado como **Power BI Doc Fácil Hub (PBI Hub)**; site oficial para o público: `https://www.powerbidocfacil.com.br`.
- Para disponibilizar o instalador em link público (ex.: site), **GitHub Releases em repositório privado** não servem como download anônimo; usar hospedagem com URL pública, ou repositório público dedicado só a artefatos de release.
- Os dados extraídos usados para montar a documentação Word ficam em disco (pasta `Resultado/Arquivos/` por projeto); o SQLite `doc_facil.db` guarda histórico de execuções, caminho de resultado e estatísticas — não substitui os arquivos da extração para regerar o `.docx` sem essa pasta.
- Avisos do SmartScreen ou bloqueios por política do Windows em `.exe` não assinados não se eliminam só com ajustes de código ou de build; distribuição sem atrito para terceiros costuma exigir assinatura de código (Authenticode).
