/** Textos da página Ajuda (pt-BR, en, es). Mantidos centralizados para leitura e revisão. */

export type HelpLang = "pt-BR" | "en" | "es";

export interface HelpSectionCopy {
  id: string;
  title: string;
  paragraphs: string[];
  orderedSteps?: string[];
  bullets?: string[];
  ctas?: Array<{ to: string; label: string }>;
}

export interface HelpFaqItemCopy {
  id: string;
  question: string;
  answerParagraphs: string[];
}

export interface HelpPageCopy {
  title: string;
  subtitle: string;
  introParagraphs: string[];
  termsBefore: string;
  termsLink: string;
  termsAfter: string;
  tocTitle: string;
  tocIntro: string;
  tocEntries: Array<{ id: string; label: string }>;
  sections: HelpSectionCopy[];
  faqSectionTitle: string;
  faqIntro: string;
  faqItems: HelpFaqItemCopy[];
  footerTermsLine: string;
}

const HUB_URL = "https://www.powerbidocfacil.com.br";

export const HELP_COPY: Record<HelpLang, HelpPageCopy> = {
  "pt-BR": {
    title: "Ajuda",
    subtitle:
      "Guia objetivo para usar o Power BI Doc Fácil no dia a dia — do primeiro relatório à análise do modelo e à IA.",
    introParagraphs: [
      "Este aplicativo lê arquivos .pbix (relatórios do Power BI salvos no seu computador), extrai informações do modelo de dados e monta um documento Word com tabelas, colunas, medidas em DAX, relacionamentos, fontes e diagramas. Opcionalmente, uma IA pode redigir um texto de visão geral (overview) com base nesses metadados.",
      `Os arquivos que o app guarda para você (configurações, histórico, chaves de API dos provedores de IA etc.) ficam na pasta de dados do aplicativo no Windows — em geral em "%LOCALAPPDATA%\\PowerBI-Doc-Facil\\". Não ficam dentro da pasta onde o programa está instalado.`,
      "Use o índice abaixo para ir direto ao tema. Em várias seções há atalhos para as telas correspondentes.",
    ],
    termsBefore: "Para direitos, responsabilidades e limitações do software, consulte também os ",
    termsLink: "Termos de Uso",
    termsAfter: ".",
    tocTitle: "Índice",
    tocIntro: "Clique em um tópico para rolar até a seção.",
    tocEntries: [
      { id: "secao-visao-geral", label: "Visão geral e fluxo típico" },
      { id: "secao-inicio", label: "Início (painel)" },
      { id: "secao-gerar-doc", label: "Gerar Doc" },
      { id: "secao-analises", label: "Análises" },
      { id: "secao-config", label: "Configurações" },
      { id: "secao-provedores", label: "Provedores de IA" },
      { id: "secao-organizacao", label: "Minha organização e Hub" },
      { id: "secao-entrar", label: "Entrar (nuvem)" },
      { id: "secao-atualizacoes", label: "Atualizações do aplicativo" },
      { id: "secao-idioma", label: "Idioma da interface" },
      { id: "secao-apoiar", label: "Apoiar o projeto" },
      { id: "secao-faq", label: "Problemas comuns (FAQ)" },
    ],
    sections: [
      {
        id: "secao-visao-geral",
        title: "Visão geral e fluxo típico",
        paragraphs: [
          "Um arquivo .pbix contém o relatório visual e o modelo semântico (tabelas, colunas, medidas, relações entre tabelas etc.). O Doc Fácil não substitui o Power BI: ele documenta o que está dentro do PBIX para facilitar governança, revisão e onboarding da equipe.",
          "Fluxo sugerido para quem está começando: (1) coloque os PBIX numa pasta; (2) em Gerar Doc, escolha essa pasta e gere o relatório; (3) abra o Word e a pasta de resultado; (4) em Análises, explore indicadores e o grafo de dependências das medidas DAX se quiser aprofundar.",
          "Você pode gerar documentação sem usar IA — apenas metadados e diagramas. A IA é opcional e serve principalmente para texto explicativo no documento, não para alterar o modelo.",
        ],
        ctas: [{ to: "/generate", label: "Ir para Gerar Doc" }],
      },
      {
        id: "secao-inicio",
        title: "Início (painel)",
        paragraphs: [
          "A tela Início resume o uso do aplicativo neste computador: quantidade de projetos documentados, totais de tabelas, colunas, medidas e relacionamentos, além de gráficos por período e por provedor de IA.",
          "Na parte inferior você encontra execuções recentes: data, arquivos processados, se houve IA e tempos aproximados. Isso ajuda a localizar de novo uma geração e a comparar duração entre execuções.",
        ],
        ctas: [{ to: "/", label: "Ir para Início" }],
      },
      {
        id: "secao-gerar-doc",
        title: "Gerar Doc",
        orderedSteps: [
          "Escolha a pasta que contém um ou mais arquivos .pbix (ou use o botão para procurar pastas no Windows).",
          "Decida se deseja incluir descrição gerada por IA no documento. Se sim, é preciso ter ao menos um provedor configurado em Provedores de IA e escolher o provedor (ou deixar o padrão). Se não quiser IA, desmarque a opção — a documentação será montada só com metadados e diagrama.",
          "Em “Contexto enviado para IA”, escolha Amostra para enviar um recorte representativo do modelo (economiza tokens e custo) ou Completo para enviar todos os metadados extraídos (mais contexto para a IA, porém mais tokens e tempo em modelos grandes).",
          "Opcionalmente, use o campo de instruções adicionais para orientar o tom da IA (por exemplo: público-alvo, foco em certas áreas do negócio).",
          "Clique em Gerar relatório e aguarde. Ao terminar, use Abrir pasta para ir direto ao resultado ou Ver grafo para abrir a análise do último conjunto processado.",
        ],
        paragraphs: [
          "Onde os arquivos são salvos: se você definiu um local padrão de exportação em Configurações, cada PBIX gera uma subpasta com nome do arquivo e data/hora. Se não houver pasta padrão, o aplicativo cria uma pasta “Resultado” ao lado de cada arquivo .pbix.",
          "Na pasta de resultado há o documento Word e os arquivos usados para análises (por exemplo dados extraídos do modelo). Guardar essa pasta permite voltar a Análises depois sem precisar rodar tudo de novo — o histórico no app complementa isso, mas os arquivos detalhados ficam no disco.",
          "Após a geração, a tela pode mostrar um resumo de tempo (extração, IA, montagem do documento) por dashboard — útil para entender onde a execução foi mais longa.",
        ],
        ctas: [
          { to: "/generate", label: "Ir para Gerar Doc" },
          { to: "/config", label: "Configurações de exportação" },
        ],
      },
      {
        id: "secao-analises",
        title: "Análises",
        paragraphs: [
          "Em Análises você revisa gerações anteriores: pode buscar por execução, escolher o conjunto (dataset) extraído de um PBIX e ver números resumidos do modelo (tabelas, colunas, medidas, fontes, relacionamentos).",
          "O destaque é o grafo de dependências entre medidas DAX: ele mostra como as medidas se referenciam umas às outras. Use a busca e os filtros de classificação para focar em medidas base, derivadas ou de alto nível. Há modo tela cheia para examinar modelos grandes com mais conforto.",
          "O atalho “Ver grafo” na tela Gerar Doc, após concluir uma execução, leva você a esta área já contextualizada na última saída.",
        ],
        ctas: [{ to: "/analysis", label: "Ir para Análises" }],
      },
      {
        id: "secao-config",
        title: "Configurações",
        paragraphs: [
          "Aqui você define a logo que aparece no cabeçalho do Word (o aplicativo guarda uma cópia local da imagem para não perder a referência se o arquivo original mudar de lugar) e o local padrão onde as pastas de resultado serão criadas.",
          "O aplicativo lê o modelo a partir dos arquivos .pbix — não é necessário informar o caminho do Power BI Desktop na tela principal.",
        ],
        ctas: [{ to: "/config", label: "Ir para Configurações" }],
      },
      {
        id: "secao-provedores",
        title: "Provedores de IA",
        paragraphs: [
          "Para gerar texto com IA você precisa cadastrar pelo menos um provedor: Google (Gemini), OpenAI, Claude (Anthropic), OpenRouter ou um modelo local (por exemplo Ollama/LM Studio) com URL base. Você pode ter várias configurações, marcar uma como padrão e desabilitar outras sem apagá-las.",
          "As chaves de API ficam apenas neste computador e são armazenadas de forma cifrada no Windows. O aplicativo não envia suas chaves para servidores do fabricante do Doc Fácil.",
          "Se você personalizar o template de prompt avançado, use os placeholders sugeridos na própria tela ({tables}, {measures}, {relationships} etc.) para a IA receber trechos reais do modelo; caso contrário, o texto pode ficar genérico.",
        ],
        bullets: [
          "Provedor padrão: usado quando você escolhe a opção de provedor padrão em Gerar Doc.",
          "Provedor desabilitado: continua na lista, mas não aparece para seleção na geração até ser habilitado de novo.",
        ],
        ctas: [{ to: "/providers", label: "Ir para Provedores de IA" }],
      },
      {
        id: "secao-organizacao",
        title: "Minha organização e Hub",
        paragraphs: [
          "A tela Minha organização apresenta o Power BI Doc Fácil Hub (PBI Hub) — uma linha futura de produto na nuvem para centralizar projetos, equipes e documentação corporativa. O aplicativo desktop que você usa hoje continua sendo o centro da extração local.",
          `Para novidades e lista de espera, o site oficial é ${HUB_URL}.`,
        ],
        ctas: [{ to: "/organization", label: "Ir para Minha organização" }],
      },
      {
        id: "secao-entrar",
        title: "Entrar (recursos na nuvem)",
        paragraphs: [
          "O fluxo “Entrar” é opcional e voltado a quem usa uma API web do ecossistema Doc Fácil (organização na nuvem, envio de documentação etc.). Você informa a URL da API, e-mail e senha conforme o ambiente da sua organização.",
          "Isso é independente dos provedores de IA usados na geração local do Word — são propósitos diferentes.",
        ],
        ctas: [{ to: "/login", label: "Ir para Entrar" }],
      },
      {
        id: "secao-atualizacoes",
        title: "Atualizações do aplicativo",
        paragraphs: [
          "Quando uma versão nova é publicada no GitHub, pode aparecer um aviso no topo da janela com link para baixar o instalador. Você pode adiar com “Agora não”; o aviso pode voltar em uma verificação posterior.",
          "Manter o app atualizado garante correções de erro e melhorias na extração e na interface.",
        ],
      },
      {
        id: "secao-idioma",
        title: "Idioma da interface",
        paragraphs: [
          "No aplicativo instalado (Windows), o seletor de idioma fica na barra de título, ao lado dos botões da janela. Os textos da interface alternam entre português do Brasil, inglês e espanhol.",
          "Se você abrir o frontend em modo navegador durante desenvolvimento, o seletor pode aparecer na área superior da página — o comportamento segue o mesmo princípio.",
        ],
      },
      {
        id: "secao-apoiar",
        title: "Apoiar o projeto",
        paragraphs: [
          "No rodapé do menu lateral há o botão Apoiar Projeto, que abre opções para contribuir com o desenvolvimento. Isso não afeta o funcionamento técnico do aplicativo; é apenas uma forma voluntária de manter o projeto.",
        ],
      },
    ],
    faqSectionTitle: "Problemas comuns (FAQ)",
    faqIntro: "Respostas objetivas. Para o passo a passo completo, consulte as seções acima.",
    faqItems: [
      {
        id: "faq-pbix-oque",
        question: "O que é um arquivo .pbix?",
        answerParagraphs: [
          "É o arquivo de relatório do Power BI Desktop ao salvar o trabalho no computador. Dentro dele estão as páginas visuais do relatório e o modelo de dados (tabelas, medidas DAX, relacionamentos). O Doc Fácil lê esse pacote para montar a documentação técnica.",
        ],
      },
      {
        id: "faq-sem-pbix",
        question: 'Por que aparece erro de "pasta sem fontes"?',
        answerParagraphs: [
          "A pasta escolhida em Gerar Doc precisa conter pelo menos um arquivo .pbix ou um projeto Power BI (.pbip / pastas .Report e .SemanticModel). Subpastas vazias ou só outros tipos de arquivo não bastam. Confira o caminho e tente de novo.",
        ],
      },
      {
        id: "faq-pbip-oque",
        question: "O que é um projeto .pbip?",
        answerParagraphs: [
          "É o formato de projeto do Power BI em que o modelo semântico e o relatório ficam em pastas separadas (TMDL/TMSL + PBIR), em arquivos de texto. Não é preciso ter o Power BI Desktop aberto: o Doc Fácil lê as pastas direto do disco.",
          "Selecione a pasta raiz do projeto (onde está o .pbip ou as pastas .Report e .SemanticModel) ou uma pasta pai que contenha um ou mais projetos — inclusive dentro de subpastas.",
          "Projetos com live connection podem ter só a pasta .Report — nesse caso a documentação cobre o relatório e avisa que o modelo local não está disponível.",
        ],
      },
      {
        id: "faq-ia-provedor",
        question: "Por que não consigo usar IA?",
        answerParagraphs: [
          "É obrigatório ter pelo menos um provedor de IA habilitado em Provedores de IA, com chave válida. Em Gerar Doc, a opção de incluir descrição por IA precisa estar marcada e um provedor selecionado (ou o padrão). Se quiser só metadados e diagrama, desmarque a IA.",
        ],
      },
      {
        id: "faq-onde-word",
        question: "Onde encontro o Word gerado?",
        answerParagraphs: [
          "Após Gerar relatório, use Abrir pasta na própria tela ou vá manualmente: se não houver pasta padrão em Configurações, procure a pasta Resultado ao lado do arquivo .pbix; se houver pasta padrão, cada execução costuma criar uma subpasta com nome do arquivo e data/hora dentro desse local.",
        ],
      },
      {
        id: "faq-amostra-completo",
        question: "Amostra e Completo na IA — qual a diferença?",
        answerParagraphs: [
          "Amostra envia um recorte representativo do modelo para economizar tokens (custo e tempo). Completo envia todos os metadados extraídos — útil para modelos que você quer descrever com máximo detalhe, com mais custo e tempo de processamento.",
        ],
      },
      {
        id: "faq-dados-local",
        question: "Onde ficam salvas minhas configurações e chaves?",
        answerParagraphs: [
          "No Windows, os dados do usuário do aplicativo ficam tipicamente em %LOCALAPPDATA%\\PowerBI-Doc-Facil\\. Isso inclui configuração, histórico e credenciais locais — não a pasta de instalação do executável.",
        ],
      },
      {
        id: "faq-desktop-necessario",
        question: "Preciso instalar o Power BI Desktop no mesmo PC?",
        answerParagraphs: [
          "O aplicativo não pede o caminho do Power BI Desktop na interface principal. Você precisa dos arquivos .pbix acessíveis em disco; o uso do Desktop é no seu fluxo de trabalho de modelagem, não como pré-requisito explícito nessa tela.",
        ],
      },
      {
        id: "faq-hub",
        question: "Preciso do Hub ou login para usar o Doc Fácil no PC?",
        answerParagraphs: [
          "Não. O trabalho principal — extrair o PBIX e gerar o Word — é local. Hub e login na nuvem são opcionais para recursos futuros ou organização online, conforme sua empresa habilitar.",
        ],
      },
    ],
    footerTermsLine: "Dúvidas sobre licença e limitações legais continuam descritas nos ",
  },
  en: {
    title: "Help",
    subtitle:
      "A clear guide to using Power BI Doc Facil day to day — from your first report to model analysis and AI.",
    introParagraphs: [
      "This application reads .pbix files (Power BI reports saved on your computer), extracts semantic model information, and builds a Word document with tables, columns, DAX measures, relationships, sources, and diagrams. Optionally, AI can draft an overview narrative based on that metadata.",
      `Files the app stores for you (settings, history, AI provider API keys, etc.) live in the Windows application data folder — typically "%LOCALAPPDATA%\\PowerBI-Doc-Facil\\". They are not stored next to the installed program files.`,
      "Use the index below to jump to a topic. Several sections include shortcuts to the matching screens.",
    ],
    termsBefore: "For rights, responsibilities, and software limitations, also read the ",
    termsLink: "Terms of Use",
    termsAfter: ".",
    tocTitle: "Contents",
    tocIntro: "Choose a topic to scroll to that section.",
    tocEntries: [
      { id: "secao-visao-geral", label: "Overview and typical workflow" },
      { id: "secao-inicio", label: "Home (dashboard)" },
      { id: "secao-gerar-doc", label: "Generate Doc" },
      { id: "secao-analises", label: "Analysis" },
      { id: "secao-config", label: "Settings" },
      { id: "secao-provedores", label: "AI providers" },
      { id: "secao-organizacao", label: "My organization and Hub" },
      { id: "secao-entrar", label: "Sign in (cloud)" },
      { id: "secao-atualizacoes", label: "App updates" },
      { id: "secao-idioma", label: "Interface language" },
      { id: "secao-apoiar", label: "Support the project" },
      { id: "secao-faq", label: "Common issues (FAQ)" },
    ],
    sections: [
      {
        id: "secao-visao-geral",
        title: "Overview and typical workflow",
        paragraphs: [
          "A .pbix file holds both the report visuals and the semantic model (tables, columns, measures, relationships). Doc Facil does not replace Power BI — it documents what is inside the PBIX to support governance, review, and team onboarding.",
          "Suggested flow for newcomers: (1) put PBIX files in a folder; (2) in Generate Doc, select that folder and run generation; (3) open the Word file and result folder; (4) in Analysis, explore indicators and the DAX measure dependency graph if you need depth.",
          "You can generate documentation without AI — metadata and diagrams only. AI is optional and mainly adds explanatory text to the document; it does not change your model.",
        ],
        ctas: [{ to: "/generate", label: "Go to Generate Doc" }],
      },
      {
        id: "secao-inicio",
        title: "Home (dashboard)",
        paragraphs: [
          "Home summarizes usage on this computer: projects documented, totals for tables, columns, measures, and relationships, plus charts by period and AI provider.",
          "Recent runs at the bottom show date, files processed, whether AI was used, and approximate timings — handy to find a run again and compare duration.",
        ],
        ctas: [{ to: "/", label: "Go to Home" }],
      },
      {
        id: "secao-gerar-doc",
        title: "Generate Doc",
        orderedSteps: [
          "Pick the folder that contains one or more .pbix files (or use the button to browse folders on Windows).",
          "Decide whether to include AI-generated description. If yes, you need at least one provider set up under AI Providers and you select the provider (or use the default). If you do not want AI, clear the option — documentation will include metadata and diagram only.",
          'Under “Context sent to AI”, choose Sample to send a representative slice of the model (saves tokens and cost) or Full to send all extracted metadata (more context for the AI, but more tokens and time on large models).',
          "Optionally use the additional instructions field to steer tone or focus (audience, business areas, etc.).",
          'Click Generate report and wait. When done, use Open folder to jump to the output or View graph to open analysis for the latest run.',
        ],
        paragraphs: [
          "Where files are saved: if you set a default export folder in Settings, each PBIX creates its own subfolder named with the file and timestamp. If none is set, the app creates a Result folder next to each .pbix file.",
          "The result folder contains the Word document and files used for analyses (e.g. extracted model data). Keeping that folder lets you return to Analysis later without re-running everything — the in-app history complements this, but detailed files stay on disk.",
          "After generation, the screen may show a timing summary (extraction, AI, document build) per dashboard — useful to see which phase took longest.",
        ],
        ctas: [
          { to: "/generate", label: "Go to Generate Doc" },
          { to: "/config", label: "Export settings" },
        ],
      },
      {
        id: "secao-analises",
        title: "Analysis",
        paragraphs: [
          "Analysis lets you review past runs: search by execution, pick the dataset extracted from a PBIX, and see summary counts for the model (tables, columns, measures, sources, relationships).",
          "The DAX measure dependency graph shows how measures reference each other. Use search and classification filters to focus on base, derived, or top-level measures. Fullscreen helps with large models.",
          'The View graph shortcut on Generate Doc, after a run completes, brings you here in context for the latest output.',
        ],
        ctas: [{ to: "/analysis", label: "Go to Analysis" }],
      },
      {
        id: "secao-config",
        title: "Settings",
        paragraphs: [
          "Here you set the logo for the Word header (the app keeps a local copy so the image still works if the original file moves) and the default location where result folders are created.",
          "The app reads the model from your .pbix files — you do not need to supply a Power BI Desktop path on the main screen.",
        ],
        ctas: [{ to: "/config", label: "Go to Settings" }],
      },
      {
        id: "secao-provedores",
        title: "AI providers",
        paragraphs: [
          "To generate AI text you need at least one provider: Google (Gemini), OpenAI, Claude (Anthropic), OpenRouter, or a local model (e.g. Ollama/LM Studio) with a base URL. You can keep multiple profiles, mark one as default, and disable others without deleting them.",
          "API keys stay on this computer only and are stored encrypted on Windows. They are not uploaded to Doc Facil vendor servers.",
          "If you customize the advanced prompt template, use the placeholders shown on that screen ({tables}, {measures}, {relationships}, etc.) so the model receives real excerpts; otherwise output may stay generic.",
        ],
        bullets: [
          "Default provider: used when you choose the default provider option on Generate Doc.",
          "Disabled provider: remains in the list but is not selectable until enabled again.",
        ],
        ctas: [{ to: "/providers", label: "Go to AI Providers" }],
      },
      {
        id: "secao-organizacao",
        title: "My organization and Hub",
        paragraphs: [
          "My organization introduces Power BI Doc Facil Hub (PBI Hub) — a future cloud line for centralizing projects, teams, and enterprise documentation. The desktop app you use today remains the hub for local extraction.",
          `For updates and waitlist information, the official site is ${HUB_URL}.`,
        ],
        ctas: [{ to: "/organization", label: "Go to My organization" }],
      },
      {
        id: "secao-entrar",
        title: "Sign in (cloud features)",
        paragraphs: [
          'Sign in is optional and targets users of a Doc Facil web API (cloud organization, uploading documentation, etc.). You enter your API base URL, email, and password as provided by your environment.',
          "This is separate from AI providers used for local Word generation — different purpose.",
        ],
        ctas: [{ to: "/login", label: "Go to Sign in" }],
      },
      {
        id: "secao-atualizacoes",
        title: "App updates",
        paragraphs: [
          "When a new release is published on GitHub, a banner may appear at the top with a link to download the installer. You can dismiss it with Not now; it may show again after a later check.",
          "Staying up to date brings bug fixes and improvements to extraction and the UI.",
        ],
      },
      {
        id: "secao-idioma",
        title: "Interface language",
        paragraphs: [
          "In the installed Windows app, the language switcher sits on the title bar next to the window controls. You can switch the UI between Brazilian Portuguese, English, and Spanish.",
          "If you run the frontend in the browser during development, the switcher may appear at the top of the page — same idea.",
        ],
      },
      {
        id: "secao-apoiar",
        title: "Support the project",
        paragraphs: [
          'At the bottom of the sidebar, Support Project opens options to contribute to development. This does not change how the app works; it is voluntary.',
        ],
      },
    ],
    faqSectionTitle: "Common issues (FAQ)",
    faqIntro: "Short answers. For full step-by-step guidance, see the sections above.",
    faqItems: [
      {
        id: "faq-pbix-oque",
        question: "What is a .pbix file?",
        answerParagraphs: [
          "It is the Power BI Desktop report file when you save work locally. It contains report pages and the data model (tables, DAX measures, relationships). Doc Facil reads that package to build technical documentation.",
        ],
      },
      {
        id: "faq-sem-pbix",
        question: 'Why do I see a "folder has no sources" error?',
        answerParagraphs: [
          "The folder you chose in Generate Doc must contain at least one .pbix file or a Power BI project (.pbip / .Report and .SemanticModel folders). Empty subfolders or only other file types are not enough. Check the path and try again.",
        ],
      },
      {
        id: "faq-pbip-oque",
        question: "What is a .pbip project?",
        answerParagraphs: [
          "It is the Power BI project format where the semantic model and report live in separate folders (TMDL/TMSL + PBIR) as text files. Power BI Desktop does not need to be open — Doc Facil reads the folders directly from disk.",
          "Select the project root folder (where the .pbip file or .Report and .SemanticModel folders are) or a parent folder containing one or more projects, including inside subfolders.",
          "Live connection projects may only have a .Report folder — documentation will cover the report and note that no local model is available.",
        ],
      },
      {
        id: "faq-ia-provedor",
        question: "Why can't I use AI?",
        answerParagraphs: [
          "You need at least one enabled AI provider in AI Providers with a valid key. On Generate Doc, turn on AI description and pick a provider (or the default). For metadata and diagram only, turn AI off.",
        ],
      },
      {
        id: "faq-onde-word",
        question: "Where is my Word file?",
        answerParagraphs: [
          'After Generate report, use Open folder on that screen or browse manually: without a default folder in Settings, look for a Result folder next to the .pbix; with a default folder, each run usually creates a dated subfolder there.',
        ],
      },
      {
        id: "faq-amostra-completo",
        question: "Sample vs Full for AI — what is the difference?",
        answerParagraphs: [
          "Sample sends a representative slice of the model to save tokens (cost and time). Full sends all extracted metadata — better when you want maximum detail, with higher cost and processing time.",
        ],
      },
      {
        id: "faq-dados-local",
        question: "Where are my settings and keys stored?",
        answerParagraphs: [
          "On Windows, user data typically lives under %LOCALAPPDATA%\\PowerBI-Doc-Facil\\ — settings, history, and local credentials — not the program install folder.",
        ],
      },
      {
        id: "faq-desktop-necessario",
        question: "Do I need Power BI Desktop installed on this PC?",
        answerParagraphs: [
          "The main UI does not ask for a Power BI Desktop path. You need .pbix files on disk; Desktop is part of your modeling workflow, not an explicit requirement on this screen.",
        ],
      },
      {
        id: "faq-hub",
        question: "Do I need Hub or login to use Doc Facil on the PC?",
        answerParagraphs: [
          "No. Core work — extract PBIX and generate Word — is local. Hub and cloud login are optional for future or online organization features when your company enables them.",
        ],
      },
    ],
    footerTermsLine: "Licensing and legal limitations are described in the ",
  },
  es: {
    title: "Ayuda",
    subtitle:
      "Guía clara para usar Power BI Doc Facil cada día: desde el primer informe hasta el análisis del modelo y la IA.",
    introParagraphs: [
      "Esta aplicación lee archivos .pbix (informes de Power BI guardados en su equipo), extrae información del modelo semántico y genera un documento Word con tablas, columnas, medidas DAX, relaciones, fuentes y diagramas. Opcionalmente, una IA puede redactar un texto de visión general (overview) basado en esos metadatos.",
      `Los archivos que la app guarda para usted (ajustes, historial, claves API de proveedores de IA, etc.) están en la carpeta de datos de la aplicación en Windows — normalmente "%LOCALAPPDATA%\\PowerBI-Doc-Facil\\". No están junto a los archivos de instalación del programa.`,
      "Use el índice siguiente para ir al tema. En varias secciones hay accesos directos a las pantallas correspondientes.",
    ],
    termsBefore: "Para derechos, responsabilidades y limitaciones del software, consulte también los ",
    termsLink: "Términos de uso",
    termsAfter: ".",
    tocTitle: "Índice",
    tocIntro: "Elija un tema para desplazarse hasta esa sección.",
    tocEntries: [
      { id: "secao-visao-geral", label: "Visión general y flujo habitual" },
      { id: "secao-inicio", label: "Inicio (panel)" },
      { id: "secao-gerar-doc", label: "Generar Doc" },
      { id: "secao-analises", label: "Análisis" },
      { id: "secao-config", label: "Configuración" },
      { id: "secao-provedores", label: "Proveedores de IA" },
      { id: "secao-organizacao", label: "Mi organización y Hub" },
      { id: "secao-entrar", label: "Entrar (nube)" },
      { id: "secao-atualizacoes", label: "Actualizaciones de la aplicación" },
      { id: "secao-idioma", label: "Idioma de la interfaz" },
      { id: "secao-apoiar", label: "Apoyar el proyecto" },
      { id: "secao-faq", label: "Problemas frecuentes (FAQ)" },
    ],
    sections: [
      {
        id: "secao-visao-geral",
        title: "Visión general y flujo habitual",
        paragraphs: [
          "Un archivo .pbix contiene las páginas del informe y el modelo semántico (tablas, columnas, medidas, relaciones). Doc Facil no sustituye a Power BI: documenta lo que hay dentro del PBIX para gobernanza, revisión e incorporación del equipo.",
          "Flujo sugerido para empezar: (1) coloque los PBIX en una carpeta; (2) en Generar Doc, elija esa carpeta y genere el informe; (3) abra el Word y la carpeta de resultado; (4) en Análisis, explore indicadores y el grafo de dependencias DAX si necesita profundizar.",
          "Puede generar documentación sin IA — solo metadatos y diagramas. La IA es opcional y añade texto explicativo; no modifica el modelo.",
        ],
        ctas: [{ to: "/generate", label: "Ir a Generar Doc" }],
      },
      {
        id: "secao-inicio",
        title: "Inicio (panel)",
        paragraphs: [
          "La pantalla Inicio resume el uso en este equipo: proyectos documentados, totales de tablas, columnas, medidas y relaciones, gráficos por periodo y por proveedor de IA.",
          "Las ejecuciones recientes muestran fecha, archivos procesados, si hubo IA y tiempos aproximados — útil para encontrar de nuevo una ejecución y comparar duración.",
        ],
        ctas: [{ to: "/", label: "Ir a Inicio" }],
      },
      {
        id: "secao-gerar-doc",
        title: "Generar Doc",
        orderedSteps: [
          "Elija la carpeta con uno o más archivos .pbix (o use el botón para buscar carpetas en Windows).",
          "Decida si incluye descripción generada por IA. Si sí, necesita al menos un proveedor configurado en Proveedores de IA y elegir el proveedor (o el predeterminado). Si no quiere IA, desactive la opción — la documentación será solo metadatos y diagrama.",
          'En “Contexto enviado a la IA”, elija Muestra para enviar una muestra representativa del modelo (ahorra tokens y costo) o Completo para enviar todos los metadatos extraídos (más contexto para la IA, pero más tokens y tiempo en modelos grandes).',
          "Opcionalmente use instrucciones adicionales para orientar el tono (audiencia, áreas de negocio, etc.).",
          "Pulse Generar informe y espere. Al terminar, use Abrir carpeta para ir al resultado o Ver grafo para abrir el análisis de la última salida.",
        ],
        paragraphs: [
          "Dónde se guardan los archivos: si definió una carpeta predeterminada de exportación en Configuración, cada PBIX crea una subcarpeta con nombre del archivo y fecha/hora. Si no, la app crea una carpeta Resultado junto a cada .pbix.",
          "En la carpeta de resultado están el Word y los archivos usados en análisis (datos extraídos del modelo). Conservar esa carpeta permite volver a Análisis después sin repetir todo — el historial en la app complementa esto, pero el detalle está en disco.",
          "Tras la generación puede aparecer un resumen de tiempo (extracción, IA, montaje del documento) por conjunto — útil para ver qué fase tardó más.",
        ],
        ctas: [
          { to: "/generate", label: "Ir a Generar Doc" },
          { to: "/config", label: "Configuración de exportación" },
        ],
      },
      {
        id: "secao-analises",
        title: "Análisis",
        paragraphs: [
          "En Análisis revisa ejecuciones anteriores: busque por ejecución, elija el conjunto extraído de un PBIX y vea totales del modelo (tablas, columnas, medidas, fuentes, relaciones).",
          "El grafo de dependencias entre medidas DAX muestra cómo se referencian entre sí. Use búsqueda y filtros de clasificación para enfocarse en medidas base, derivadas o de alto nivel. Hay pantalla completa para modelos grandes.",
          'El acceso Ver grafo en Generar Doc, tras completar una ejecución, le lleva aquí con contexto de la última salida.',
        ],
        ctas: [{ to: "/analysis", label: "Ir a Análisis" }],
      },
      {
        id: "secao-config",
        title: "Configuración",
        paragraphs: [
          "Aquí define el logo del encabezado del Word (la app guarda una copia local por si el archivo original cambia de lugar) y la ubicación predeterminada donde se crearán las carpetas de resultado.",
          "La aplicación lee el modelo desde los archivos .pbix — no hace falta indicar la ruta de Power BI Desktop en la pantalla principal.",
        ],
        ctas: [{ to: "/config", label: "Ir a Configuración" }],
      },
      {
        id: "secao-provedores",
        title: "Proveedores de IA",
        paragraphs: [
          "Para texto con IA necesita al menos un proveedor: Google (Gemini), OpenAI, Claude (Anthropic), OpenRouter o un modelo local (p. ej. Ollama/LM Studio) con URL base. Puede tener varios perfiles, marcar uno como predeterminado y deshabilitar otros sin borrarlos.",
          "Las claves API permanecen solo en este equipo y se almacenan cifradas en Windows. No se envían a servidores del fabricante de Doc Facil.",
          "Si personaliza la plantilla de prompt avanzado, use los marcadores de posición que muestra la pantalla ({tables}, {measures}, {relationships}, etc.) para que la IA reciba fragmentos reales del modelo; si no, el texto puede ser genérico.",
        ],
        bullets: [
          "Proveedor predeterminado: se usa cuando elige la opción de predeterminado en Generar Doc.",
          "Proveedor deshabilitado: sigue en la lista pero no se puede elegir hasta habilitarlo de nuevo.",
        ],
        ctas: [{ to: "/providers", label: "Ir a Proveedores de IA" }],
      },
      {
        id: "secao-organizacao",
        title: "Mi organización y Hub",
        paragraphs: [
          "Mi organización presenta Power BI Doc Fácil Hub (PBI Hub) — una línea futura en la nube para centralizar proyectos, equipos y documentación corporativa. La aplicación de escritorio sigue siendo el centro de la extracción local.",
          `Para novedades y lista de espera, el sitio oficial es ${HUB_URL}.`,
        ],
        ctas: [{ to: "/organization", label: "Ir a Mi organización" }],
      },
      {
        id: "secao-entrar",
        title: "Entrar (recursos en la nube)",
        paragraphs: [
          "Entrar es opcional y va dirigido a quien usa una API web del ecosistema Doc Facil (organización en la nube, envío de documentación, etc.). Introduce la URL de la API, correo y contraseña según tu entorno.",
          "Es independiente de los proveedores de IA usados para generar el Word localmente — propósitos distintos.",
        ],
        ctas: [{ to: "/login", label: "Ir a Entrar" }],
      },
      {
        id: "secao-atualizacoes",
        title: "Actualizaciones de la aplicación",
        paragraphs: [
          "Cuando hay una versión nueva en GitHub puede aparecer un aviso superior con enlace para descargar el instalador. Puede posponer con Ahora no; el aviso puede repetirse tras una verificación posterior.",
          "Mantener la app actualizada aporta correcciones y mejoras en extracción e interfaz.",
        ],
      },
      {
        id: "secao-idioma",
        title: "Idioma de la interfaz",
        paragraphs: [
          "En la aplicación instalada (Windows), el selector de idioma está en la barra de título junto a los botones de ventana. Puede alternar entre portugués de Brasil, inglés y español.",
          "Si abre el frontend en el navegador durante el desarrollo, el selector puede aparecer arriba en la página — mismo principio.",
        ],
      },
      {
        id: "secao-apoiar",
        title: "Apoyar el proyecto",
        paragraphs: [
          "Al pie del menú lateral, Apoyar Proyecto abre opciones para contribuir al desarrollo. No cambia el funcionamiento técnico; es voluntario.",
        ],
      },
    ],
    faqSectionTitle: "Problemas frecuentes (FAQ)",
    faqIntro: "Respuestas breves. Para el paso a paso completo, consulte las secciones superiores.",
    faqItems: [
      {
        id: "faq-pbix-oque",
        question: "¿Qué es un archivo .pbix?",
        answerParagraphs: [
          "Es el archivo de informe de Power BI Desktop al guardar el trabajo en el equipo. Contiene las páginas visuales y el modelo de datos (tablas, medidas DAX, relaciones). Doc Facil lee ese paquete para armar la documentación técnica.",
        ],
      },
      {
        id: "faq-sem-pbix",
        question: '¿Por qué aparece error de "carpeta sin fuentes"?',
        answerParagraphs: [
          "La carpeta elegida en Generar Doc debe contener al menos un archivo .pbix o un proyecto Power BI (.pbip / carpetas .Report y .SemanticModel). Subcarpetas vacías u otros tipos de archivo no bastan. Revise la ruta e intente de nuevo.",
        ],
      },
      {
        id: "faq-pbip-oque",
        question: "¿Qué es un proyecto .pbip?",
        answerParagraphs: [
          "Es el formato de proyecto de Power BI en el que el modelo semántico y el informe están en carpetas separadas (TMDL/TMSL + PBIR) como archivos de texto. No hace falta tener Power BI Desktop abierto: Doc Facil lee las carpetas directamente del disco.",
          "Seleccione la carpeta raíz del proyecto (donde está el .pbip o las carpetas .Report y .SemanticModel) o una carpeta padre con uno o más proyectos, incluso dentro de subcarpetas.",
          "Los proyectos con live connection pueden tener solo la carpeta .Report — la documentación cubrirá el informe e indicará que no hay modelo local disponible.",
        ],
      },
      {
        id: "faq-ia-provedor",
        question: "¿Por qué no puedo usar IA?",
        answerParagraphs: [
          "Debe tener al menos un proveedor de IA habilitado en Proveedores de IA con clave válida. En Generar Doc, active la opción de descripción por IA y elija un proveedor (o el predeterminado). Si solo quiere metadatos y diagrama, desactive la IA.",
        ],
      },
      {
        id: "faq-onde-word",
        question: "¿Dónde está el Word generado?",
        answerParagraphs: [
          "Tras Generar informe use Abrir carpeta en esa pantalla o busque manualmente: sin carpeta predeterminada en Configuración, suele haber una carpeta Resultado junto al .pbix; con carpeta predeterminada, cada ejecución suele crear una subcarpeta con fecha dentro de ese lugar.",
        ],
      },
      {
        id: "faq-amostra-completo",
        question: "¿En qué se diferencian Muestra y Completo para la IA?",
        answerParagraphs: [
          "Muestra envía una muestra representativa del modelo para ahorrar tokens (costo y tiempo). Completo envía todos los metadatos extraídos — útil cuando quiere máximo detalle, con mayor costo y tiempo de proceso.",
        ],
      },
      {
        id: "faq-dados-local",
        question: "¿Dónde se guardan mi configuración y claves?",
        answerParagraphs: [
          "En Windows, los datos de usuario suelen estar en %LOCALAPPDATA%\\PowerBI-Doc-Facil\\ — configuración, historial y credenciales locales — no en la carpeta de instalación.",
        ],
      },
      {
        id: "faq-desktop-necessario",
        question: "¿Necesito Power BI Desktop en el mismo PC?",
        answerParagraphs: [
          "La interfaz principal no pide la ruta de Power BI Desktop. Necesita archivos .pbix accesibles en disco; el Desktop forma parte de su flujo de modelado, no es un requisito explícito en esta pantalla.",
        ],
      },
      {
        id: "faq-hub",
        question: "¿Necesito el Hub o iniciar sesión para usar Doc Facil en el PC?",
        answerParagraphs: [
          "No. Lo principal — extraer el PBIX y generar el Word — es local. Hub e inicio de sesión en la nube son opcionales para funciones futuras u organización online si su empresa las habilita.",
        ],
      },
    ],
    footerTermsLine: "Las dudas sobre licencia y límites legales siguen descritas en los ",
  },
};
