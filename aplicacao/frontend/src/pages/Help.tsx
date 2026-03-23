import { useState } from "react";
import { Link } from "react-router-dom";
import { PbiDesktopHelpContent } from "../components/PbiDesktopHelpContent";
import { Page, Accordion, InfoDialog } from "../components/ui";
import type { AccordionItem } from "../components/ui/Accordion";
import { useI18n } from "../i18n";
import styles from "./Help.module.css";

export function Help() {
  const { language } = useI18n();
  const [pbiHelpOpen, setPbiHelpOpen] = useState(false);

  const copy = {
    "pt-BR": {
      title: "Ajuda e perguntas frequentes",
      subtitle:
        "Encontre respostas rápidas sobre como configurar e usar o Power BI Doc Fácil no dia a dia.",
      intro:
        "Se você estiver começando agora, recomendamos ler as perguntas abaixo na ordem. Em caso de dúvida sobre direitos, responsabilidades e limitações do software, consulte também os ",
      terms: "Termos de Uso",
      sectionTitle: "Perguntas frequentes",
    },
    en: {
      title: "Help and FAQ",
      subtitle:
        "Find quick answers about how to configure and use Power BI Doc Facil in your daily work.",
      intro:
        "If you are just getting started, we recommend reading the questions below in order. If you have questions about rights, responsibilities, and software limitations, also review the ",
      terms: "Terms of Use",
      sectionTitle: "Frequently asked questions",
    },
    es: {
      title: "Ayuda y preguntas frecuentes",
      subtitle:
        "Encuentra respuestas rápidas sobre cómo configurar y usar Power BI Doc Facil en el día a día.",
      intro:
        "Si estás comenzando ahora, te recomendamos leer las preguntas abajo en orden. Si tienes dudas sobre derechos, responsabilidades y limitaciones del software, consulta también los ",
      terms: "Términos de uso",
      sectionTitle: "Preguntas frecuentes",
    },
  }[language];

  const faqItems: AccordionItem[] = [
    {
      id: "o-que-e",
      question:
        language === "pt-BR"
          ? "O que é o Power BI Doc Fácil?"
          : language === "en"
            ? "What is Power BI Doc Facil?"
            : "¿Qué es Power BI Doc Facil?",
      answer: (
        <>
          <p>
            {language === "pt-BR" &&
              "O Power BI Doc Fácil é uma ferramenta para gerar documentação técnica dos seus arquivos .pbix do Power BI, incluindo tabelas, colunas, medidas, relacionamentos e diagramas do modelo."}
            {language === "en" &&
              "Power BI Doc Facil is a tool to generate technical documentation for your Power BI .pbix files, including tables, columns, measures, relationships, and model diagrams."}
            {language === "es" &&
              "Power BI Doc Facil es una herramienta para generar documentación técnica de tus archivos .pbix de Power BI, incluyendo tablas, columnas, medidas, relaciones y diagramas del modelo."}
          </p>
          <p>
            {language === "pt-BR" &&
              "Você pode gerar documentação apenas com metadados ou complementar com descrições geradas por IA, usando diferentes provedores configuráveis."}
            {language === "en" &&
              "You can generate documentation using only metadata, or enrich it with AI‑generated descriptions using different configurable providers."}
            {language === "es" &&
              "Puedes generar documentación solo con metadatos o complementarla con descripciones generadas por IA usando diferentes proveedores configurables."}
          </p>
        </>
      ),
    },
    {
      id: "como-gerar",
      question:
        language === "pt-BR"
          ? "Como gerar a documentação de um relatório?"
          : language === "en"
            ? "How do I generate documentation for a report?"
            : "¿Cómo generar la documentación de un informe?",
      answer: (
        <>
          <p>
            {language === "pt-BR" &&
              "Acesse o menu Gerar documentação, selecione uma pasta que contenha um ou mais arquivos .pbix e escolha se deseja usar IA para enriquecer a documentação."}
            {language === "en" &&
              "Open the Generate documentation menu, select a folder that contains one or more .pbix files, and decide whether to use AI to enrich the documentation."}
            {language === "es" &&
              "Accede al menú Generar documentación, selecciona una carpeta que contenga uno o más archivos .pbix y elige si deseas usar IA para enriquecer la documentación."}
          </p>
          <p>
            {language === "pt-BR" &&
              "A pasta pode ter vários arquivos .pbix: o app identifica cada um e gera a documentação de forma automática para todos os modelos encontrados."}
            {language === "en" &&
              "The folder may contain several .pbix files: the app detects each one and automatically generates documentation for all detected models."}
            {language === "es" &&
              "La carpeta puede contener varios archivos .pbix: la aplicación detecta cada uno y genera la documentación automáticamente para todos los modelos encontrados."}
          </p>
          <p>
            {language === "pt-BR" &&
              "Em seguida, clique em Iniciar. O app irá extrair o modelo semântico, gerar os arquivos de saída e mostrar o status da execução."}
            {language === "en" &&
              "Then click Start. The app will extract the semantic model, generate the output files, and show the execution status."}
            {language === "es" &&
              "Luego haz clic en Iniciar. La aplicación extraerá el modelo semántico, generará los archivos de salida y mostrará el estado de la ejecución."}
          </p>
        </>
      ),
    },
    {
      id: "saidas",
      question:
        language === "pt-BR"
          ? "Onde a documentação gerada é salva e em qual formato?"
          : language === "en"
            ? "Where is the generated documentation saved and in what format?"
            : "¿Dónde se guarda la documentación generada y en qué formato?",
      answer: (
        <>
          <p>
            {language === "pt-BR" &&
              "A documentação é salva na pasta de saída definida no fluxo de geração, normalmente ao lado dos arquivos .pbix selecionados."}
            {language === "en" &&
              "Documentation is saved in the output folder defined in the generation flow, usually next to the selected .pbix files."}
            {language === "es" &&
              "La documentación se guarda en la carpeta de salida definida en el flujo de generación, normalmente junto a los archivos .pbix seleccionados."}
          </p>
          <p>
            {language === "pt-BR" &&
              "Para cada arquivo .pbix processado, o app gera arquivos Word com a documentação detalhada e diagramas do modelo em formato de imagem, facilitando o uso em manuais, wikis ou apresentações."}
            {language === "en" &&
              "For each processed .pbix file, the app generates Word documents with detailed documentation and model diagrams as images, making it easy to use in manuals, wikis, or presentations."}
            {language === "es" &&
              "Para cada archivo .pbix procesado, la aplicación genera documentos Word con la documentación detallada y diagramas del modelo en formato de imagen, facilitando su uso en manuales, wikis o presentaciones."}
          </p>
        </>
      ),
    },
    {
      id: "configuracoes",
      question:
        language === "pt-BR"
          ? "Quais configurações são necessárias para usar o app?"
          : language === "en"
            ? "What settings are required to use the app?"
            : "¿Qué configuraciones son necesarias para usar la aplicación?",
      answer: (
        <>
          <p>
            {language === "pt-BR" &&
              "Na prática, você precisa apenas garantir duas coisas na tela Configurações:"}
            {language === "en" &&
              "In practice, there are two main things you need to configure on the Settings screen:"}
            {language === "es" &&
              "En la práctica, hay dos cosas principales que debes configurar en la pantalla de Configuración:"}
          </p>
          <ul>
            <li>
              {language === "pt-BR" &&
                "Informar corretamente o caminho do Power BI Desktop (PBIDesktop.exe), que é usado para abrir e analisar os modelos."}
              {language === "en" &&
                "Provide the correct path to Power BI Desktop (PBIDesktop.exe), which is used to open and analyze the models."}
              {language === "es" &&
                "Indicar correctamente la ruta de Power BI Desktop (PBIDesktop.exe), que se usa para abrir y analizar los modelos."}
            </li>
            <li>
              {language === "pt-BR" &&
                "Se for usar descrições geradas por IA, ter pelo menos um provedor de IA configurado na tela Provedores de IA."}
              {language === "en" &&
                "If you want AI‑generated descriptions, configure at least one AI provider on the AI Providers screen."}
              {language === "es" &&
                "Si quieres usar descripciones generadas por IA, configura al menos un proveedor de IA en la pantalla Proveedores de IA."}
            </li>
          </ul>
          <p>
            {language === "pt-BR" &&
              "Nessa mesma tela você também pode definir uma logo personalizada para aparecer no cabeçalho dos relatórios gerados, informando o caminho do arquivo de imagem que deseja usar."}
            {language === "en" &&
              "On the same screen you can also set a custom logo to appear in the header of generated reports by providing the path to the image file you want to use."}
            {language === "es" &&
              "En esa misma pantalla también puedes definir un logo personalizado para que aparezca en el encabezado de los informes generados, indicando la ruta del archivo de imagen que quieras usar."}
          </p>
          <p>
            {language === "pt-BR" &&
              "Se tiver dificuldade para encontrar o executável do Power BI Desktop, você pode "}
            {language === "en" &&
              "If you find it difficult to locate the Power BI Desktop executable, you can "}
            {language === "es" &&
              "Si te resulta difícil localizar el ejecutable de Power BI Desktop, puedes "}
            <a
              href="#"
              className={styles.inlineLink}
              onClick={(e) => {
                e.preventDefault();
                setPbiHelpOpen(true);
              }}
            >
              {language === "pt-BR" && "ver o passo a passo detalhado em imagens"}
              {language === "en" && "see the detailed step‑by‑step with images"}
              {language === "es" && "ver el paso a paso detallado con imágenes"}
            </a>
            .
          </p>
        </>
      ),
    },
    {
      id: "ia-provedores",
      question:
        language === "pt-BR"
          ? "Como funcionam os provedores de IA?"
          : language === "en"
            ? "How do AI providers work?"
            : "¿Cómo funcionan los proveedores de IA?",
      answer: (
        <>
          <p>
            {language === "pt-BR" &&
              "Os provedores de IA são configurados na tela Provedores de IA. Ali você informa chaves de API e modelos (por exemplo, Gemini, OpenAI, Claude ou outros), conforme os serviços que utiliza."}
            {language === "en" &&
              "AI providers are configured on the AI Providers screen. There you enter API keys and models (for example, Gemini, OpenAI, Claude, or others) according to the services you use."}
            {language === "es" &&
              "Los proveedores de IA se configuran en la pantalla Proveedores de IA. Allí indicas las claves de API y los modelos (por ejemplo, Gemini, OpenAI, Claude u otros) según los servicios que utilices."}
          </p>
          <p>
            {language === "pt-BR" &&
              "As chaves de API são armazenadas apenas localmente e de forma criptografada, para que terceiros não tenham acesso direto às credenciais."}
            {language === "en" &&
              "API keys are stored only locally and in encrypted form, so third parties do not have direct access to your credentials."}
            {language === "es" &&
              "Las claves de API se guardan solo localmente y de forma cifrada, para que terceros no tengan acceso directo a tus credenciales."}
          </p>
          <p>
            {language === "pt-BR" &&
              "Durante a geração, o app usa o provedor selecionado para sugerir descrições de tabelas, colunas e medidas. Você continua responsável por revisar o texto gerado antes de usar em produção."}
            {language === "en" &&
              "During generation, the app uses the selected provider to suggest descriptions for tables, columns, and measures. You remain responsible for reviewing the generated text before using it in production."}
            {language === "es" &&
              "Durante la generación, la aplicación usa el proveedor seleccionado para sugerir descripciones de tablas, columnas y medidas. Sigues siendo responsable de revisar el texto generado antes de usarlo en producción."}
          </p>
        </>
      ),
    },
    {
      id: "ia-personalizar",
      question:
        language === "pt-BR"
          ? "Como personalizar a IA além do prompt padrão?"
          : language === "en"
            ? "How can I customize the AI beyond the default prompt?"
            : "¿Cómo personalizar la IA más allá del prompt predeterminado?",
      answer: (
        <>
          <p>
            {language === "pt-BR" &&
              "Na tela Provedores de IA você pode ativar o template de prompt avançado para um provedor e editar o texto padrão usado nas chamadas de IA, incluindo placeholders como {tables}, {measures} e {relationships}."}
            {language === "en" &&
              "On the AI Providers screen you can enable the advanced prompt template for a provider and edit the default text used in AI calls, including placeholders such as {tables}, {measures}, and {relationships}."}
            {language === "es" &&
              "En la pantalla Proveedores de IA puedes activar la plantilla de prompt avanzada para un proveedor y editar el texto predeterminado usado en las llamadas de IA, incluyendo placeholders como {tables}, {measures} y {relationships}."}
          </p>
          <p>
            {language === "pt-BR" &&
              "Na tela Gerar documentação, você também pode escrever instruções adicionais no campo de prompt extra, que são enviadas junto com o contexto do modelo para refinar o resultado da IA sem alterar o template principal."}
            {language === "en" &&
              "On the Generate documentation screen you can also write additional instructions in the extra prompt field, which are sent along with the model context to refine the AI result without changing the main template."}
            {language === "es" &&
              "En la pantalla Generar documentación también puedes escribir instrucciones adicionales en el campo de prompt extra, que se envían junto con el contexto del modelo para refinar el resultado de la IA sin cambiar la plantilla principal."}
          </p>
        </>
      ),
    },
    {
      id: "organizacao",
      question:
        language === "pt-BR"
          ? "O que será possível fazer em Minha organização?"
          : language === "en"
            ? "What will I be able to do in My organization?"
            : "¿Qué será posible hacer en Mi organización?",
      answer: (
        <>
          <p>
            {language === "pt-BR" &&
              "A área Minha organização ainda está em desenvolvimento e será oferecida como um serviço pago para times que desejam centralizar a gestão da documentação."}
            {language === "en" &&
              "The My organization area is still under development and will be offered as a paid service for teams that want to centralize documentation management."}
            {language === "es" &&
              "El área Mi organización aún está en desarrollo y se ofrecerá como un servicio de pago para equipos que deseen centralizar la gestión de la documentación."}
          </p>
          <p>
            {language === "pt-BR" &&
              "A partir dela, você poderá estruturar projetos e times, controlar versões e histórico dos modelos semânticos e publicar um portal interno para consulta rápida da documentação pela equipe."}
            {language === "en" &&
              "From there you will be able to structure projects and teams, track versions and history of semantic models, and publish an internal portal for quick documentation access by the team."}
            {language === "es" &&
              "Desde allí podrás estructurar proyectos y equipos, controlar versiones e historial de los modelos semánticos y publicar un portal interno para que el equipo consulte rápidamente la documentación."}
          </p>
        </>
      ),
    },
  ];

  return (
    <Page title={copy.title} subtitle={copy.subtitle}>
      <div className={styles.content}>
        <p className={styles.intro}>
          {copy.intro}
          <Link to="/terms" className={styles.termsLink}>
            {copy.terms}
          </Link>
          .
        </p>
        <section>
          <h2 className={styles.sectionTitle}>{copy.sectionTitle}</h2>
          <Accordion items={faqItems} />
        </section>
        <InfoDialog
          open={pbiHelpOpen}
          title={
            language === "pt-BR"
              ? "Como localizar o executável do Power BI Desktop"
              : language === "en"
                ? "How to locate the Power BI Desktop executable"
                : "Cómo localizar el ejecutable de Power BI Desktop"
          }
          onClose={() => setPbiHelpOpen(false)}
          wide
        >
          <PbiDesktopHelpContent language={language} />
        </InfoDialog>
      </div>
    </Page>
  );
}
