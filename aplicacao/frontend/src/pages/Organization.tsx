import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Page, Card, Button } from "../components/ui";
import { openExternalUrl } from "../desktop-api";
import { useI18n } from "../i18n";
import { fetchHubConfig } from "../lib/hub/syncQueue";
import styles from "./Organization.module.css";

/** Site oficial: informações e lista de espera do Power BI Doc Fácil Hub (PBI Hub). */
const HUB_SITE_URL = "https://www.powerbidocfacil.com.br";

export function Organization() {
  const { language } = useI18n();
  const [connected, setConnected] = useState(false);

  const copy = {
    "pt-BR": {
      title: "Minha Organização",
      subtitle:
        "O Power BI Doc Fácil Hub (PBI Hub) está em desenvolvimento: gestão na nuvem para centralizar projetos, times, documentos e colaboração.",
      badge: "Em breve",
      connectedBadge: "Conta conectada",
      syncBadge: "Sincronização em breve",
      connectedText: "Você está autenticado na API web. O envio automático de documentação será habilitado em uma atualização futura.",
      signIn: "Entrar na conta",
      heroTitle: "Escale a documentação do seu time com o Hub",
      description:
        "Gestão na nuvem, histórico de versões, fluxos de aprovação e um portal para o time encontrar a documentação — complementando o que você já faz no app desktop.",
      teamsTitle: "Organização centralizada",
      teamsText: "Um só lugar para modelos, versões e anexos — menos planilhas e pastas espalhadas.",
      versionTitle: "Versões e aprovações",
      versionText: "Saiba o que mudou entre entregas e defina etapas antes de publicar a documentação oficial — com trilha para auditoria.",
      portalTitle: "Portal de conhecimento",
      portalText: "Consulte documentação e contexto pelo navegador, alinhando negócio, TI e governança.",
      learnMore: "Clique aqui para saber mais",
    },
    en: {
      title: "My Organization",
      subtitle:
        "Power BI Doc Fácil Hub (PBI Hub) is in development: cloud management to centralize projects, teams, documents, and collaboration.",
      badge: "Coming soon",
      connectedBadge: "Account connected",
      syncBadge: "Sync coming soon",
      connectedText: "You are signed in to the web API. Automatic documentation upload will be enabled in a future update.",
      signIn: "Sign in",
      heroTitle: "Scale your team's documentation with the Hub",
      description:
        "Cloud management, version history, approval workflows, and a portal for the team to find documentation — complementing what you already do in the desktop app.",
      teamsTitle: "Centralized organization",
      teamsText: "One place for models, versions, and attachments — fewer spreadsheets and scattered folders.",
      versionTitle: "Versions and approvals",
      versionText: "See what changed between deliveries and define steps before publishing official documentation — with an audit trail.",
      portalTitle: "Knowledge portal",
      portalText: "Browse documentation and context in the browser, aligning business, IT, and governance.",
      learnMore: "Click here to learn more",
    },
    es: {
      title: "Mi Organización",
      subtitle:
        "Power BI Doc Fácil Hub (PBI Hub) está en desarrollo: gestión en la nube para centralizar proyectos, equipos, documentos y colaboración.",
      badge: "Próximamente",
      connectedBadge: "Cuenta conectada",
      syncBadge: "Sincronización próximamente",
      connectedText: "Estás autenticado en la API web. El envío automático de documentación se habilitará en una actualización futura.",
      signIn: "Iniciar sesión",
      heroTitle: "Escala la documentación de tu equipo con el Hub",
      description:
        "Gestión en la nube, historial de versiones, flujos de aprobación y un portal para que el equipo encuentre la documentación — complementando lo que ya haces en el escritorio.",
      teamsTitle: "Organización centralizada",
      teamsText: "Un solo lugar para modelos, versiones y anexos — menos hojas de cálculo y carpetas dispersas.",
      versionTitle: "Versiones y aprobaciones",
      versionText: "Ve qué cambió entre entregas y define etapas antes de publicar la documentación oficial — con trazabilidad para auditoría.",
      portalTitle: "Portal de conocimiento",
      portalText: "Consulta documentación y contexto en el navegador, alineando negocio, TI y gobernanza.",
      learnMore: "Haz clic aquí para saber más",
    },
  }[language];

  useEffect(() => {
    fetchHubConfig()
      .then((config) => setConnected(Boolean(config.has_token)))
      .catch(() => setConnected(false));
  }, []);

  return (
    <Page title={copy.title} subtitle={copy.subtitle}>
      <div className={styles.hero}>
        <Card className={styles.heroCard}>
          <div className={styles.badgeRow}>
            <span className={styles.badge}>{connected ? copy.connectedBadge : copy.badge}</span>
            {connected ? <span className={styles.badgeMuted}>{copy.syncBadge}</span> : null}
          </div>
          {connected ? <p className={styles.connectedText}>{copy.connectedText}</p> : null}
          <h2 className={styles.title}>{copy.heroTitle}</h2>
          <p className={styles.description}>{copy.description}</p>
          <div className={styles.featureGrid}>
            <div className={styles.featureItem}><strong>{copy.teamsTitle}</strong><span>{copy.teamsText}</span></div>
            <div className={styles.featureItem}><strong>{copy.versionTitle}</strong><span>{copy.versionText}</span></div>
            <div className={styles.featureItem}><strong>{copy.portalTitle}</strong><span>{copy.portalText}</span></div>
          </div>
          <div className={styles.actions}>
            {!connected ? (
              <Link to="/login">
                <Button>{copy.signIn}</Button>
              </Link>
            ) : null}
            <Button variant="secondary" onClick={() => openExternalUrl(HUB_SITE_URL)}>
              {copy.learnMore}
            </Button>
          </div>
        </Card>
      </div>
    </Page>
  );
}
