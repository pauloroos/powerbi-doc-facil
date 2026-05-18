import { useEffect, useMemo, useState } from "react";
import { Button } from "./Button";
import { openExternalUrl } from "../../desktop-api";
import styles from "./DonationCard.module.css";
import { useI18n } from "../../i18n";
import { getCachedContributors, syncPublicManifest, type Contributor, type ContributorTier } from "../../lib/publicManifest";

interface DonationCardProps {
  open: boolean;
  onClose: () => void;
}

type DonationTab = "support" | "credits";

const urls = {
  apoiaSe: {
    metaGeral: "https://apoia.se/powerbidocfacil",
    metaMensal: "https://apoia.se/powerbidocfacil-mensal",
  },
  coffee: "https://app.abacatepay.com/pay/bill_bQBRBaqb0zEc30q44cU2rFXR",
  supporter: "https://app.abacatepay.com/pay/bill_5CLCFP416g14xBbfEDSjSmaC",
  maintainer: "https://app.abacatepay.com/pay/bill_jLcWLWPXwLrfTMsRApuaCng3",
  pix: "https://nubank.com.br/cobrar/nd4cn/69b8a820-ff33-422e-a0a9-e17c275ef539",
};

const abacatePayUrl = "https://abacatepay.com/";

const TIER_ORDER: ContributorTier[] = ["maintainer", "supporter", "coffee"];

async function getCurrentAppVersion(): Promise<string> {
  try {
    const appInfo = await window.electronAPI?.getAppInfo?.();
    return appInfo?.version || import.meta.env.VITE_APP_VERSION;
  } catch {
    return import.meta.env.VITE_APP_VERSION;
  }
}

function groupContributors(contributors: Contributor[], tierLabels: Record<ContributorTier, string>) {
  return TIER_ORDER.map((tier) => ({
    tier,
    label: tierLabels[tier],
    items: contributors.filter((c) => c.tier === tier),
  })).filter((group) => group.items.length > 0);
}

export function DonationCard({ open, onClose }: DonationCardProps) {
  const { language } = useI18n();
  const [activeTab, setActiveTab] = useState<DonationTab>("support");
  const [contributors, setContributors] = useState<Contributor[]>(() => getCachedContributors());
  const [creditsLoading, setCreditsLoading] = useState(false);

  const copy = {
    "pt-BR": {
      title: "Apoie o Power BI Doc Fácil",
      subtitle:
        "Sua contribuição ajuda a manter a ferramenta ativa, evoluindo e chegando a mais pessoas. Os mesmos canais estão no app desktop.",
      tabSupport: "Apoiar",
      tabCredits: "Créditos",
      creditsIntro: "Agradecemos a quem apoia o projeto. A lista é atualizada periodicamente a partir do repositório público de releases.",
      creditsEmpty: "Ainda não há nomes na lista ou a sincronização não foi concluída. Tente novamente em alguns instantes.",
      creditsLoading: "Atualizando lista de créditos…",
      tierMaintainer: "Mantenedores",
      tierSupporter: "Apoiadores",
      tierCoffee: "Café pro Dev",
      closeAria: "Fechar modal de apoio",
      contribute: "Contribuir",
      officialSite: "Conhecer o site oficial",
      disclaimer:
        "Utilizamos a plataforma brasileira de pagamentos Abacate Pay para realizar as cobranças. Ela é amplamente utilizada e 100% confiável.",
      maintainerReceiptNote:
        "Destinado a doações com valores livres via PIX: para entrar na lista de mantenedores com contribuições acima de R$ 50, envie o comprovante para powebidocfacil@gmail.com.",
      apoiaHeading: "Metas do projeto",
      apoiaIntro:
        "Financiamento coletivo para investir em funcionalidades e manter o projeto no ar. As campanhas abaixo são processadas pelo Apoia.se.",
      platformApoia: "Campanha no Apoia.se",
      metaGeralTitle: "Meta geral",
      metaGeralDesc:
        "Destinada a novas funcionalidades e ao desenvolvimento do produto. Quando a meta é atingida, o valor é aplicado nessa linha.",
      metaMensalTitle: "Meta mensal",
      metaMensalDesc:
        "Apoio recorrente para custos contínuos e para manter o Power BI Doc Fácil disponível para a comunidade.",
      openCampaign: "Abrir campanha",
      oneTimeHeading: "Doações avulsas",
      oneTimeIntro:
        "Quer agradecer o projeto com uma contribuição única? São valores pontuais — um reconhecimento pelo trabalho no Power BI Doc Fácil, sem compromisso de recorrência. PIX e cartão processados com segurança pela Abacate Pay.",
      options: [
        { id: "coffee", title: "Café pro Dev", amount: "R$ 5", methods: "PIX e cartão", description: "Um pequeno apoio para manter o projeto vivo.", benefit: "Ideal para quem quer incentivar a continuidade do projeto com uma contribuição rápida." },
        { id: "supporter", title: "Apoiador do Projeto", amount: "R$ 20", methods: "PIX e cartão", description: "Ajude a acelerar o desenvolvimento do Power BI Doc Fácil.", benefit: "Seu apoio contribui para melhorias, novas funcionalidades e manutenção da ferramenta." },
        { id: "maintainer", title: "Mantenedor", amount: "R$ 50", methods: "PIX e cartão", description: "Contribua de forma mais significativa com o crescimento do projeto.", benefit: "Seu nome será incluído nos créditos oficiais do Power BI Doc Fácil como mantenedor." },
        { id: "pix", title: "Outro Valor", amount: "Valor livre", methods: "Somente PIX", description: "Para quem quiser contribuir com qualquer outro valor diferente das opções acima.", benefit: "O link abre a página do Nubank para copiar o código PIX e concluir a doação com o valor desejado." },
      ],
    },
    en: {
      title: "Support Power BI Doc Facil",
      subtitle:
        "Your contribution helps keep the tool active and evolving. The same options are available in the desktop app.",
      tabSupport: "Support",
      tabCredits: "Credits",
      creditsIntro: "Thank you to everyone who supports the project. The list is updated periodically from the public releases repository.",
      creditsEmpty: "No names on the list yet, or sync has not finished. Try again in a moment.",
      creditsLoading: "Updating credits list…",
      tierMaintainer: "Maintainers",
      tierSupporter: "Supporters",
      tierCoffee: "Coffee for Dev",
      closeAria: "Close support dialog",
      contribute: "Contribute",
      officialSite: "Visit the official site",
      disclaimer:
        "We use the Brazilian payment platform Abacate Pay to process charges. It is widely used and fully trustworthy.",
      maintainerReceiptNote:
        "For free-amount donations via PIX: to join the maintainers list with contributions above R$ 50, send the receipt to powebidocfacil@gmail.com.",
      apoiaHeading: "Project goals",
      apoiaIntro:
        "Crowdfunding to fund features and keep the project running. The campaigns below are hosted on Apoia.se.",
      platformApoia: "Campaign on Apoia.se",
      metaGeralTitle: "General goal",
      metaGeralDesc:
        "Focused on new features and product development. When the goal is reached, funds go toward that roadmap.",
      metaMensalTitle: "Monthly goal",
      metaMensalDesc:
        "Recurring support for ongoing costs and keeping Power BI Doc Facil available to the community.",
      openCampaign: "Open campaign",
      oneTimeHeading: "One-time donations",
      oneTimeIntro:
        "Want to say thanks with a single contribution? These are one-off tips — a thank-you for Power BI Doc Facil, with no recurring commitment. PIX and card are processed securely by Abacate Pay.",
      options: [
        { id: "coffee", title: "Coffee for Dev", amount: "R$ 5", methods: "PIX and card", description: "A small contribution to help keep the project alive.", benefit: "Ideal for anyone who wants to encourage the project's continuity with a quick contribution." },
        { id: "supporter", title: "Project Supporter", amount: "R$ 20", methods: "PIX and card", description: "Help accelerate Power BI Doc Facil development.", benefit: "Your support contributes to improvements, new features, and maintenance of the tool." },
        { id: "maintainer", title: "Maintainer", amount: "R$ 50", methods: "PIX and card", description: "Contribute more significantly to the project's growth.", benefit: "Your name will be included in the official Power BI Doc Facil credits as a maintainer." },
        { id: "pix", title: "Other Amount", amount: "Custom amount", methods: "PIX only", description: "For anyone who wants to contribute any amount different from the options above.", benefit: "The link opens the Nubank page so you can copy the PIX code and complete the donation with your desired amount." },
      ],
    },
    es: {
      title: "Apoya Power BI Doc Facil",
      subtitle:
        "Tu contribución ayuda a mantener la herramienta activa, evolucionando y llegando a más personas. Los mismos canales están en la app de escritorio.",
      tabSupport: "Apoyar",
      tabCredits: "Créditos",
      creditsIntro: "Agradecemos a quienes apoyan el proyecto. La lista se actualiza periódicamente desde el repositorio público de releases.",
      creditsEmpty: "Aún no hay nombres en la lista o la sincronización no terminó. Intenta de nuevo en unos instantes.",
      creditsLoading: "Actualizando lista de créditos…",
      tierMaintainer: "Mantenedores",
      tierSupporter: "Apoyadores",
      tierCoffee: "Café para Dev",
      closeAria: "Cerrar diálogo de apoyo",
      contribute: "Contribuir",
      officialSite: "Conocer el sitio oficial",
      disclaimer:
        "Usamos la plataforma brasileña de pagos Abacate Pay para procesar los cobros. Es ampliamente utilizada y totalmente confiable.",
      maintainerReceiptNote:
        "Destinado a donaciones con montos libres vía PIX: para entrar en la lista de mantenedores con aportes superiores a R$ 50, envía el comprobante a powebidocfacil@gmail.com.",
      apoiaHeading: "Metas del proyecto",
      apoiaIntro:
        "Financiamiento colectivo para invertir en funcionalidades y mantener el proyecto en marcha. Las campañas siguientes están en Apoia.se.",
      platformApoia: "Campaña en Apoia.se",
      metaGeralTitle: "Meta general",
      metaGeralDesc:
        "Destinada a nuevas funcionalidades y al desarrollo del producto. Cuando se alcanza la meta, el valor se aplica a esa línea.",
      metaMensalTitle: "Meta mensual",
      metaMensalDesc:
        "Apoyo recurrente para costos continuos y para mantener Power BI Doc Facil disponible para la comunidad.",
      openCampaign: "Abrir campaña",
      oneTimeHeading: "Donaciones puntuales",
      oneTimeIntro:
        "¿Quieres agradecer con una contribución única? Son montos puntuales — un reconocimiento al trabajo en Power BI Doc Facil, sin compromiso de recurrencia. PIX y tarjeta procesados de forma segura con Abacate Pay.",
      options: [
        { id: "coffee", title: "Café para Dev", amount: "R$ 5", methods: "PIX y tarjeta", description: "Un pequeño apoyo para mantener vivo el proyecto.", benefit: "Ideal para quien quiere incentivar la continuidad del proyecto con una contribución rápida." },
        { id: "supporter", title: "Apoyo al Proyecto", amount: "R$ 20", methods: "PIX y tarjeta", description: "Ayuda a acelerar el desarrollo de Power BI Doc Facil.", benefit: "Tu apoyo contribuye a mejoras, nuevas funcionalidades y mantenimiento de la herramienta." },
        { id: "maintainer", title: "Mantenedor", amount: "R$ 50", methods: "PIX y tarjeta", description: "Contribuye de forma más significativa al crecimiento del proyecto.", benefit: "Tu nombre será incluido en los créditos oficiales de Power BI Doc Facil como mantenedor." },
        { id: "pix", title: "Otro Valor", amount: "Valor libre", methods: "Solo PIX", description: "Para quien quiera contribuir con cualquier otro valor diferente a las opciones anteriores.", benefit: "El enlace abre la página de Nubank para copiar el código PIX y completar la donación con el valor deseado." },
      ],
    },
  }[language];

  const tierLabels = useMemo(
    () => ({
      maintainer: copy.tierMaintainer,
      supporter: copy.tierSupporter,
      coffee: copy.tierCoffee,
    }),
    [copy]
  );

  const contributorGroups = useMemo(
    () => groupContributors(contributors, tierLabels),
    [contributors, tierLabels]
  );

  useEffect(() => {
    if (!open) return;
    setContributors(getCachedContributors());
    let cancelled = false;
    setCreditsLoading(true);
    (async () => {
      const version = await getCurrentAppVersion();
      await syncPublicManifest(version);
      if (!cancelled) {
        setContributors(getCachedContributors());
        setCreditsLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [open]);

  useEffect(() => {
    if (!open) setActiveTab("support");
  }, [open]);

  if (!open) return null;

  return (
    <div className={styles.overlay} role="dialog" aria-modal="true" aria-labelledby="donation-dialog-title">
      <div className={styles.backdrop} onClick={onClose} aria-hidden="true" />
      <div className={styles.dialog}>
        <div className={styles.header}>
          <div>
            <h2 id="donation-dialog-title" className={styles.title}>{copy.title}</h2>
            <p className={styles.text}>{copy.subtitle}</p>
          </div>
          <button type="button" className={styles.closeButton} onClick={onClose} aria-label={copy.closeAria}>
            ×
          </button>
        </div>

        <div className={styles.tabBar} role="tablist" aria-label={copy.title}>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "support"}
            className={activeTab === "support" ? `${styles.tab} ${styles.tabActive}` : styles.tab}
            onClick={() => setActiveTab("support")}
          >
            {copy.tabSupport}
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "credits"}
            className={activeTab === "credits" ? `${styles.tab} ${styles.tabActive}` : styles.tab}
            onClick={() => setActiveTab("credits")}
          >
            {copy.tabCredits}
          </button>
        </div>

        {activeTab === "support" ? (
          <>
            <section className={styles.apoiaSection} aria-labelledby="donation-apoia-heading">
              <h3 id="donation-apoia-heading" className={styles.sectionHeading}>
                {copy.apoiaHeading}
              </h3>
              <p className={styles.sectionIntro}>{copy.apoiaIntro}</p>
              <div className={styles.apoiaGrid}>
                <div className={styles.apoiaCard}>
                  <div>
                    <div className={styles.apoiaHeadline}>{copy.metaGeralTitle}</div>
                    <p className={styles.apoiaPlatformHint}>{copy.platformApoia}</p>
                  </div>
                  <p className={styles.apoiaDescription}>{copy.metaGeralDesc}</p>
                  <Button
                    size="small"
                    variant="secondary"
                    className={styles.apoiaButton}
                    onClick={() => openExternalUrl(urls.apoiaSe.metaGeral)}
                  >
                    {copy.openCampaign} ↗
                  </Button>
                </div>
                <div className={styles.apoiaCard}>
                  <div>
                    <div className={styles.apoiaHeadline}>{copy.metaMensalTitle}</div>
                    <p className={styles.apoiaPlatformHint}>{copy.platformApoia}</p>
                  </div>
                  <p className={styles.apoiaDescription}>{copy.metaMensalDesc}</p>
                  <Button
                    size="small"
                    variant="secondary"
                    className={styles.apoiaButton}
                    onClick={() => openExternalUrl(urls.apoiaSe.metaMensal)}
                  >
                    {copy.openCampaign} ↗
                  </Button>
                </div>
              </div>
            </section>

            <section className={styles.oneTimeSection} aria-labelledby="donation-onetime-heading">
              <h3 id="donation-onetime-heading" className={styles.sectionHeading}>
                {copy.oneTimeHeading}
              </h3>
              <p className={styles.sectionIntro}>{copy.oneTimeIntro}</p>
              <div className={styles.optionGrid}>
                {copy.options.map((option) => (
                  <div key={option.id} className={styles.optionCard}>
                    <div className={styles.optionTop}>
                      <div className={styles.amount}>{option.amount}</div>
                      <div className={styles.methods}>{option.methods}</div>
                    </div>
                    <div className={styles.optionTitle}>{option.title}</div>
                    <p className={styles.optionDescription}>{option.description}</p>
                    {"benefit" in option && option.benefit && <p className={styles.optionBenefit}>{option.benefit}</p>}
                    <Button size="small" variant="secondary" className={styles.optionButton} onClick={() => openExternalUrl(urls[option.id as "coffee" | "supporter" | "maintainer" | "pix"])}>
                      {copy.contribute}
                    </Button>
                  </div>
                ))}
              </div>
            </section>

            <div className={styles.disclaimerBlock}>
              <p className={styles.disclaimer}>
                {copy.disclaimer}{" "}
                <button type="button" className={styles.inlineLink} onClick={() => openExternalUrl(abacatePayUrl)}>
                  {copy.officialSite}
                </button>
              </p>
              <p className={styles.disclaimerFollow}>{copy.maintainerReceiptNote}</p>
            </div>
          </>
        ) : (
          <section className={styles.creditsSection} aria-labelledby="donation-credits-heading">
            <h3 id="donation-credits-heading" className={styles.sectionHeading}>
              {copy.tabCredits}
            </h3>
            <p className={styles.sectionIntro}>{copy.creditsIntro}</p>
            {creditsLoading && contributorGroups.length === 0 ? (
              <p className={styles.creditsStatus}>{copy.creditsLoading}</p>
            ) : contributorGroups.length === 0 ? (
              <p className={styles.creditsStatus}>{copy.creditsEmpty}</p>
            ) : (
              <div className={styles.creditsGroups}>
                {contributorGroups.map((group) => (
                  <div key={group.tier} className={styles.creditsGroup}>
                    <h4 className={styles.creditsGroupTitle}>{group.label}</h4>
                    <ul className={styles.creditsList}>
                      {group.items.map((person) => (
                        <li key={`${group.tier}-${person.name}`} className={styles.creditsItem}>
                          <span className={styles.creditsName}>{person.name}</span>
                          {person.since ? <span className={styles.creditsSince}>{person.since}</span> : null}
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}
      </div>
    </div>
  );
}
