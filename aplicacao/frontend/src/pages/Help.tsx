import { useCallback, useLayoutEffect } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Page, Accordion } from "../components/ui";
import type { AccordionItem } from "../components/ui/Accordion";
import { useI18n } from "../i18n";
import { HELP_COPY } from "./helpCopy";
import styles from "./Help.module.css";

export function Help() {
  const { language } = useI18n();
  const copy = HELP_COPY[language];
  const [searchParams, setSearchParams] = useSearchParams();

  const scrollToSection = useCallback(
    (id: string) => {
      setSearchParams({ section: id }, { replace: true });
    },
    [setSearchParams],
  );

  useLayoutEffect(() => {
    const id = searchParams.get("section");
    if (!id) return;
    const el = document.getElementById(id);
    if (!el) return;
    requestAnimationFrame(() => {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  }, [searchParams]);

  const faqAccordionItems: AccordionItem[] = copy.faqItems.map((item) => ({
    id: item.id,
    question: item.question,
    answer: (
      <>
        {item.answerParagraphs.map((p, i) => (
          <p key={i}>{p}</p>
        ))}
      </>
    ),
  }));

  return (
    <Page title={copy.title} subtitle={copy.subtitle}>
      <div className={styles.content}>
        <div className={styles.introBlock}>
          {copy.introParagraphs.map((p, i) => (
            <p key={i} className={styles.intro}>
              {p}
            </p>
          ))}
          <p className={styles.intro}>
            {copy.termsBefore}
            <Link to="/terms" className={styles.termsLink}>
              {copy.termsLink}
            </Link>
            {copy.termsAfter}
          </p>
        </div>

        <nav className={styles.tocNav} aria-label={copy.tocTitle}>
          <h2 className={styles.tocTitle}>{copy.tocTitle}</h2>
          <p className={styles.tocIntro}>{copy.tocIntro}</p>
          <ol className={styles.tocList}>
            {copy.tocEntries.map((entry) => (
              <li key={entry.id}>
                <button type="button" className={styles.tocButton} onClick={() => scrollToSection(entry.id)}>
                  {entry.label}
                </button>
              </li>
            ))}
          </ol>
        </nav>

        {copy.sections.map((section) => (
          <section key={section.id} id={section.id} className={styles.section} aria-labelledby={`heading-${section.id}`}>
            <h2 id={`heading-${section.id}`} className={styles.sectionHeading}>
              {section.title}
            </h2>
            {section.paragraphs.map((p, i) => (
              <p key={i} className={styles.prose}>
                {p}
              </p>
            ))}
            {section.orderedSteps && section.orderedSteps.length > 0 && (
              <ol className={styles.stepsList}>
                {section.orderedSteps.map((step, i) => (
                  <li key={i}>{step}</li>
                ))}
              </ol>
            )}
            {section.bullets && section.bullets.length > 0 && (
              <ul className={styles.bulletsList}>
                {section.bullets.map((b, i) => (
                  <li key={i}>{b}</li>
                ))}
              </ul>
            )}
            {section.ctas && section.ctas.length > 0 && (
              <div className={styles.ctaRow}>
                {section.ctas.map((cta) => (
                  <Link key={cta.to + cta.label} to={cta.to} className={styles.ctaLink}>
                    {cta.label}
                  </Link>
                ))}
              </div>
            )}
          </section>
        ))}

        <section id="secao-faq" className={styles.section} aria-labelledby="heading-faq">
          <h2 id="heading-faq" className={styles.sectionHeading}>
            {copy.faqSectionTitle}
          </h2>
          <p className={styles.prose}>{copy.faqIntro}</p>
          <Accordion items={faqAccordionItems} />
        </section>

        <p className={styles.footerTerms}>
          {copy.footerTermsLine}
          <Link to="/terms" className={styles.termsLink}>
            {copy.termsLink}
          </Link>
          .
        </p>
      </div>
    </Page>
  );
}
