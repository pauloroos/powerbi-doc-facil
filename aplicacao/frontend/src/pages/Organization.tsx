import { Page, Card, Button } from "../components/ui";
import { openExternalUrl } from "../desktop-api";
import { useI18n } from "../i18n";
import styles from "./Organization.module.css";

export function Organization() {
  const { language } = useI18n();
  const copy = {
    "pt-BR": {
      title: "Minha Organização",
      subtitle: "Esse recurso está em desenvolvimento e será lançado em breve para centralizar projetos, times, documentos e colaboração.",
      badge: "Em breve",
      heroTitle: "Uma área completa para gestão da documentação do seu time",
      description: "Aqui você poderá conectar sua organização, acompanhar projetos, controlar versões, compartilhar documentos e organizar o conhecimento técnico em um só lugar.",
      teamsTitle: "Projetos e times",
      teamsText: "Estruture áreas, responsáveis e iniciativas de documentação.",
      versionTitle: "Versionamento",
      versionText: "Acompanhe histórico, comparações e evolução dos modelos semânticos.",
      portalTitle: "Portal interno",
      portalText: "Publique documentação para consulta rápida por BI, dados e negócio.",
      learnMore: "Saber mais",
    },
    en: {
      title: "My Organization",
      subtitle: "This feature is under development and will be released soon to centralize projects, teams, documents, and collaboration.",
      badge: "Coming soon",
      heroTitle: "A complete area to manage your team's documentation",
      description: "Here you will be able to connect your organization, track projects, manage versions, share documents, and organize technical knowledge in one place.",
      teamsTitle: "Projects and teams",
      teamsText: "Structure areas, owners, and documentation initiatives.",
      versionTitle: "Versioning",
      versionText: "Track history, comparisons, and the evolution of semantic models.",
      portalTitle: "Internal portal",
      portalText: "Publish documentation for quick consultation by BI, data, and business teams.",
      learnMore: "Learn more",
    },
    es: {
      title: "Mi Organización",
      subtitle: "Esta funcionalidad está en desarrollo y será lanzada pronto para centralizar proyectos, equipos, documentos y colaboración.",
      badge: "Próximamente",
      heroTitle: "Un área completa para gestionar la documentación de tu equipo",
      description: "Aquí podrás conectar tu organización, seguir proyectos, controlar versiones, compartir documentos y organizar el conocimiento técnico en un solo lugar.",
      teamsTitle: "Proyectos y equipos",
      teamsText: "Estructura áreas, responsables e iniciativas de documentación.",
      versionTitle: "Versionado",
      versionText: "Acompaña historial, comparaciones y evolución de los modelos semánticos.",
      portalTitle: "Portal interno",
      portalText: "Publica documentación para consulta rápida por BI, datos y negocio.",
      learnMore: "Saber más",
    },
  }[language];

  return (
    <Page title={copy.title} subtitle={copy.subtitle}>
      <div className={styles.hero}>
        <Card className={styles.heroCard}>
          <span className={styles.badge}>{copy.badge}</span>
          <h2 className={styles.title}>{copy.heroTitle}</h2>
          <p className={styles.description}>{copy.description}</p>
          <div className={styles.featureGrid}>
            <div className={styles.featureItem}><strong>{copy.teamsTitle}</strong><span>{copy.teamsText}</span></div>
            <div className={styles.featureItem}><strong>{copy.versionTitle}</strong><span>{copy.versionText}</span></div>
            <div className={styles.featureItem}><strong>{copy.portalTitle}</strong><span>{copy.portalText}</span></div>
          </div>
          <div className={styles.actions}>
            <Button variant="secondary" onClick={() => openExternalUrl("https://pauloroosf.dev")}>{copy.learnMore}</Button>
          </div>
        </Card>
      </div>
    </Page>
  );
}
