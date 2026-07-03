import { Page } from "../components/ui";
import { useI18n } from "../i18n";
import styles from "./Terms.module.css";

export function Terms() {
  const { language } = useI18n();
  const copy = {
    "pt-BR": {
      title: "Termos de Uso do Power BI Doc Fácil",
      subtitle: "Leia atentamente estes termos antes de utilizar o software. Ao usar o aplicativo, você concorda integralmente com as condições abaixo.",
      sections: [
        {
          title: "1. Aceitação dos termos",
          paragraphs: [
            "Ao instalar, acessar ou utilizar o Power BI Doc Fácil (\"Software\"), você declara ter lido, entendido e concordado com estes Termos de Uso. Se não concordar com qualquer condição aqui descrita, não utilize o Software.",
          ],
        },
        {
          title: "2. Licença de uso",
          paragraphs: [
            "O Software é disponibilizado a você sob uma licença de uso limitada, não exclusiva, intransferível e revogável, exclusivamente para fins internos de documentação dos seus modelos Power BI.",
            "Você não adquire qualquer direito de propriedade intelectual sobre o Software, apenas o direito de uso nas condições previstas nestes termos.",
          ],
        },
        {
          title: "3. Uso permitido e restrições",
          paragraphs: [
            "É permitido ao usuário instalar e utilizar o Software em seus próprios ambientes de trabalho, gerar documentação técnica a partir de arquivos .pbix e projetos Power BI (.pbip) sob sua titularidade ou autorização e customizar a documentação gerada para uso interno ou com seus clientes.",
            "Não é permitido revender, sublicenciar, alugar, ceder ou distribuir o Software, remover avisos de copyright ou referências ao autor e projetos de origem, realizar engenharia reversa além do que já é fornecido publicamente no repositório ou utilizar o Software para fins ilícitos ou em desacordo com leis aplicáveis.",
          ],
        },
        {
          title: "4. Documentação gerada e dados do usuário",
          paragraphs: [
            "O Software processa arquivos .pbix, projetos .pbip e metadados dos modelos Power BI para gerar documentação técnica e diagramas.",
            "Os dados de negócio presentes nos seus modelos permanecem sob sua exclusiva responsabilidade. Você é o único responsável por garantir que possui direitos e permissões para tratar tais dados, bem como por proteger informações confidenciais e sensíveis.",
          ],
        },
        {
          title: "5. Uso de serviços de IA de terceiros",
          paragraphs: [
            "O Software pode se integrar a serviços de inteligência artificial de terceiros (por exemplo, Google, OpenAI, Anthropic e outros) para sugerir descrições de tabelas, colunas e medidas.",
            "A configuração e o uso desses serviços exigem chaves de API e contas contratadas diretamente por você junto aos respectivos provedores. Você é responsável por observar e cumprir os termos de uso e políticas de cada provedor, controlar quais dados serão enviados aos serviços externos de IA e revisar criticamente qualquer texto ou sugestão gerada antes de utilizá-la.",
            "O autor do Software não se responsabiliza por decisões tomadas com base em conteúdo gerado por IA nem por eventuais violações às políticas dos provedores de terceiros.",
          ],
        },
        {
          title: "6. Isenção de garantias",
          paragraphs: [
            "O Software é fornecido \"no estado em que se encontra\" (\"as is\"), sem garantias de qualquer tipo, sejam expressas ou implícitas, incluindo, sem limitação, garantias de adequação a uma finalidade específica, ausência de falhas ou funcionamento ininterrupto.",
            "Embora se busque manter a qualidade e estabilidade da ferramenta, não há garantia de que o Software estará sempre disponível, livre de erros ou compatível com todas as versões futuras do Power BI, formatos de arquivo .pbix/.pbip, componentes externos (por exemplo Graphviz) ou outros componentes.",
          ],
        },
        {
          title: "7. Limitação de responsabilidade",
          paragraphs: [
            "Em nenhuma circunstância o autor do Software será responsável por danos indiretos, incidentais, especiais, consequenciais, perda de lucros, perda de dados, interrupção de negócios ou qualquer outro prejuízo decorrente do uso ou da impossibilidade de uso do Software.",
            "A responsabilidade total, se houver, será limitada ao valor eventualmente pago por você especificamente pelo direito de uso do Software, quando aplicável.",
          ],
        },
        {
          title: "8. Propriedade intelectual e referências",
          paragraphs: [
            "O Power BI Doc Fácil é um projeto autoral que se inspira, entre outros, no repositório público PowerBI-Doc-Builder, mantido sob MIT License por Paulo Roos. As marcas, nomes comerciais e logotipos mencionados (incluindo \"Power BI\" e outros) são de propriedade de seus respectivos titulares.",
            "Nada nestes termos deve ser interpretado como concessão de direitos sobre marcas ou outros ativos de propriedade intelectual de terceiros.",
          ],
        },
        {
          title: "9. Atualizações e alterações dos termos",
          paragraphs: [
            "Estes Termos de Uso podem ser modificados a qualquer momento, a critério do autor do Software. Sempre que houver alterações relevantes, uma versão atualizada poderá ser disponibilizada junto ao repositório ou à distribuição oficial do aplicativo.",
            "O uso continuado do Software após a publicação de novos termos será considerado como aceitação das alterações.",
          ],
        },
        {
          title: "10. Lei aplicável e foro",
          paragraphs: [
            "Estes Termos de Uso serão regidos e interpretados de acordo com as leis da República Federativa do Brasil.",
            "Fica eleito o foro da comarca do domicílio do autor do Software, com exclusão de qualquer outro, por mais privilegiado que seja, para dirimir eventuais controvérsias decorrentes destes termos.",
          ],
        },
        {
          title: "11. Contato",
          paragraphs: [
            "Em caso de dúvidas, sugestões ou solicitações relacionadas ao Software ou a estes Termos de Uso, você pode entrar em contato pelos canais oficiais indicados na página do projeto ou nos materiais de distribuição.",
          ],
        },
      ],
    },
    en: {
      title: "Power BI Doc Facil Terms of Use",
      subtitle: "Read these terms carefully before using the software. By using the application, you fully agree to the conditions below.",
      sections: [
        {
          title: "1. Acceptance of terms",
          paragraphs: [
            "By installing, accessing, or using Power BI Doc Facil (\"Software\"), you acknowledge that you have read, understood, and agreed to these Terms of Use. If you do not agree with any of the conditions, do not use the Software.",
          ],
        },
        {
          title: "2. License",
          paragraphs: [
            "The Software is provided under a limited, non‑exclusive, non‑transferable, and revocable license, solely for internal use to document your Power BI models.",
            "You do not acquire any intellectual property rights over the Software, only the right to use it under the conditions set out in these terms.",
          ],
        },
        {
          title: "3. Permitted use and restrictions",
          paragraphs: [
            "You may install and use the Software in your own environments, generate technical documentation from .pbix files and Power BI projects (.pbip) that you own or are authorized to use, and customize the generated documentation for internal or client‑facing use.",
            "You may not resell, sublicense, rent, assign, or distribute the Software, remove copyright or attribution notices, perform reverse engineering beyond what is already publicly available in the repository, or use the Software for unlawful purposes or in violation of applicable laws.",
          ],
        },
        {
          title: "4. Generated documentation and user data",
          paragraphs: [
            "The Software processes .pbix files, .pbip projects, and Power BI model metadata to generate technical documentation and diagrams.",
            "Business data contained in your models remains your sole responsibility. You are solely responsible for ensuring that you have the rights and permissions to process such data and for protecting confidential or sensitive information.",
          ],
        },
        {
          title: "5. Use of third‑party AI services",
          paragraphs: [
            "The Software may integrate with third‑party artificial intelligence services (for example, Google, OpenAI, Anthropic, and others) to suggest descriptions for tables, columns, and measures.",
            "Using these services requires API keys and accounts that you contract directly with each provider. You are responsible for complying with each provider’s terms of use and policies, controlling which data is sent to external AI services, and critically reviewing any generated text before using it.",
            "The Software author is not responsible for decisions made based on AI‑generated content or for any violations of third‑party providers’ policies.",
          ],
        },
        {
          title: "6. Disclaimer of warranties",
          paragraphs: [
            "The Software is provided \"as is\", without any kind of warranty, express or implied, including, without limitation, warranties of fitness for a particular purpose, absence of defects, or uninterrupted operation.",
            "Although efforts are made to maintain quality and stability, there is no guarantee that the Software will always be available, error‑free, or compatible with all future versions of Power BI, .pbix/.pbip file formats, external components (such as Graphviz), or other components.",
          ],
        },
        {
          title: "7. Limitation of liability",
          paragraphs: [
            "In no event shall the Software author be liable for indirect, incidental, special, consequential, or punitive damages, loss of profits, loss of data, business interruption, or any other damages arising from the use of or inability to use the Software.",
            "Any total liability, if applicable, will be limited to the amount, if any, that you have paid specifically for the right to use the Software.",
          ],
        },
        {
          title: "8. Intellectual property and references",
          paragraphs: [
            "Power BI Doc Facil is an original project inspired, among others, by the public repository PowerBI‑Doc‑Builder, maintained under the MIT License by Paulo Roos. Trademarks, trade names, and logos mentioned (including \"Power BI\" and others) are the property of their respective owners.",
            "Nothing in these terms shall be construed as granting rights over third‑party trademarks or other intellectual property assets.",
          ],
        },
        {
          title: "9. Updates and amendments to the terms",
          paragraphs: [
            "These Terms of Use may be modified at any time at the discretion of the Software author. Whenever relevant changes are made, an updated version may be made available in the repository or in the official distribution of the application.",
            "Continued use of the Software after the publication of new terms will be deemed acceptance of the changes.",
          ],
        },
        {
          title: "10. Governing law and jurisdiction",
          paragraphs: [
            "These Terms of Use shall be governed by and construed in accordance with the laws of the Federative Republic of Brazil.",
            "Any disputes arising out of or relating to these terms shall be submitted to the courts of the Software author’s domicile, to the exclusion of any other jurisdiction, however privileged it may be.",
          ],
        },
        {
          title: "11. Contact",
          paragraphs: [
            "If you have questions, suggestions, or requests related to the Software or these Terms of Use, you may contact the author through the official channels indicated on the project page or in the distribution materials.",
          ],
        },
      ],
    },
    es: {
      title: "Términos de Uso de Power BI Doc Facil",
      subtitle: "Lee atentamente estos términos antes de utilizar el software. Al usar la aplicación, aceptas integralmente las condiciones siguientes.",
      sections: [
        {
          title: "1. Aceptación de los términos",
          paragraphs: [
            "Al instalar, acceder o utilizar Power BI Doc Facil (\"Software\"), declaras que has leído, entendido y aceptado estos Términos de Uso. Si no estás de acuerdo con alguna condición, no utilices el Software.",
          ],
        },
        {
          title: "2. Licencia de uso",
          paragraphs: [
            "El Software se pone a tu disposición bajo una licencia de uso limitada, no exclusiva, intransferible y revocable, exclusivamente para fines internos de documentación de tus modelos de Power BI.",
            "No adquieres ningún derecho de propiedad intelectual sobre el Software, solo el derecho de uso en las condiciones previstas en estos términos.",
          ],
        },
        {
          title: "3. Uso permitido y restricciones",
          paragraphs: [
            "El usuario puede instalar y utilizar el Software en sus propios entornos de trabajo, generar documentación técnica a partir de archivos .pbix y proyectos Power BI (.pbip) bajo su titularidad o autorización y personalizar la documentación generada para uso interno o con sus clientes.",
            "No está permitido revender, sublicenciar, alquilar, ceder o distribuir el Software, eliminar avisos de copyright o referencias al autor y proyectos de origen, realizar ingeniería inversa más allá de lo que ya está disponible públicamente en el repositorio o utilizar el Software con fines ilícitos o en desacuerdo con las leyes aplicables.",
          ],
        },
        {
          title: "4. Documentación generada y datos del usuario",
          paragraphs: [
            "El Software procesa archivos .pbix, proyectos .pbip y metadatos de los modelos de Power BI para generar documentación técnica y diagramas.",
            "Los datos de negocio presentes en tus modelos permanecen bajo tu exclusiva responsabilidad. Eres el único responsable de garantizar que tienes derechos y permisos para tratar dichos datos, así como de proteger la información confidencial o sensible.",
          ],
        },
        {
          title: "5. Uso de servicios de IA de terceros",
          paragraphs: [
            "El Software puede integrarse con servicios de inteligencia artificial de terceros (por ejemplo, Google, OpenAI, Anthropic y otros) para sugerir descripciones de tablas, columnas y medidas.",
            "La configuración y el uso de estos servicios requieren claves de API y cuentas contratadas directamente por ti con los respectivos proveedores. Eres responsable de respetar los términos de uso y políticas de cada proveedor, controlar qué datos se envían a los servicios externos de IA y revisar críticamente cualquier texto o sugerencia generada antes de utilizarla.",
            "El autor del Software no se hace responsable por decisiones tomadas basadas en contenido generado por IA ni por posibles infracciones a las políticas de los proveedores de terceros.",
          ],
        },
        {
          title: "6. Exclusión de garantías",
          paragraphs: [
            "El Software se proporciona \"tal cual\" (\"as is\"), sin garantías de ningún tipo, ya sean expresas o implícitas, incluidas, entre otras, las garantías de idoneidad para un fin específico, ausencia de fallos o funcionamiento ininterrumpido.",
            "Aunque se procura mantener la calidad y estabilidad de la herramienta, no se garantiza que el Software esté siempre disponible, libre de errores o sea compatible con todas las versiones futuras de Power BI, formatos de archivo .pbix/.pbip, componentes externos (por ejemplo Graphviz) u otros componentes.",
          ],
        },
        {
          title: "7. Limitación de responsabilidad",
          paragraphs: [
            "En ningún caso el autor del Software será responsable por daños indirectos, incidentales, especiales, consecuentes, pérdida de beneficios, pérdida de datos, interrupción del negocio o cualquier otro perjuicio derivado del uso o de la imposibilidad de uso del Software.",
            "La responsabilidad total, en su caso, se limitará al importe eventualmente pagado por ti específicamente por el derecho de uso del Software, cuando corresponda.",
          ],
        },
        {
          title: "8. Propiedad intelectual y referencias",
          paragraphs: [
            "Power BI Doc Facil es un proyecto original que se inspira, entre otros, en el repositorio público PowerBI‑Doc‑Builder, mantenido bajo la licencia MIT por Paulo Roos. Las marcas, nombres comerciales y logotipos mencionados (incluido \"Power BI\" y otros) son propiedad de sus respectivos titulares.",
            "Nada en estos términos debe interpretarse como concesión de derechos sobre marcas u otros activos de propiedad intelectual de terceros.",
          ],
        },
        {
          title: "9. Actualizaciones y modificaciones de los términos",
          paragraphs: [
            "Estos Términos de Uso pueden modificarse en cualquier momento, a criterio del autor del Software. Cuando haya cambios relevantes, se podrá poner a disposición una versión actualizada en el repositorio o en la distribución oficial de la aplicación.",
            "El uso continuado del Software después de la publicación de nuevos términos se considerará como aceptación de las modificaciones.",
          ],
        },
        {
          title: "10. Ley aplicable y jurisdicción",
          paragraphs: [
            "Estos Términos de Uso se regirán e interpretarán de conformidad con las leyes de la República Federativa de Brasil.",
            "Se elige el fuero de la comarca del domicilio del autor del Software, con exclusión de cualquier otro, por más privilegiado que sea, para resolver eventuales controversias derivadas de estos términos.",
          ],
        },
        {
          title: "11. Contacto",
          paragraphs: [
            "En caso de dudas, sugerencias o solicitudes relacionadas con el Software o con estos Términos de Uso, puedes ponerte en contacto a través de los canales oficiales indicados en la página del proyecto o en los materiales de distribución.",
          ],
        },
      ],
    },
  }[language];

  return (
    <Page title={copy.title} subtitle={copy.subtitle}>
      <div className={styles.content}>
        {copy.sections.map((section) => (
          <div key={section.title}>
            <h2 className={styles.sectionTitle}>{section.title}</h2>
            {section.paragraphs.map((paragraph) => <p key={paragraph}>{paragraph}</p>)}
          </div>
        ))}
      </div>
    </Page>
  );
}
