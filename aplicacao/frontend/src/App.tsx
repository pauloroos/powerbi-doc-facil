import { useState } from "react";
import { Routes, Route } from "react-router-dom";
import { Sidebar } from "./components/Sidebar";
import { TitleBar } from "./components/TitleBar";
import { DonationCard } from "./components/ui";
import { Home, showcaseMetrics } from "./pages/Home";
import { Generate } from "./pages/Generate";
import { Analysis } from "./pages/Analysis";
import { Config } from "./pages/Config";
import { Providers } from "./pages/Providers";
import { Login } from "./pages/Login";
import { Organization } from "./pages/Organization";
import { Help } from "./pages/Help";
import { Terms } from "./pages/Terms";
import { LanguageSwitcher } from "./components/LanguageSwitcher";
import { UpdateBanner } from "./components/UpdateBanner";
import { useI18n } from "./i18n";
import styles from "./App.module.css";

function App() {
  const [donationOpen, setDonationOpen] = useState(false);
  const { language } = useI18n();

  const skipLabel = {
    "pt-BR": "Pular para o conteúdo",
    en: "Skip to content",
    es: "Ir al contenido",
  }[language];

  return (
    <div className={styles.wrapper}>
      <button type="button" className={styles.skipLink} onClick={() => document.getElementById("main")?.focus()}>
        {skipLabel}
      </button>
      <TitleBar />
      <div className={styles.layout}>
        <Sidebar onOpenDonation={() => setDonationOpen(true)} />
        <main id="main" className={styles.main} tabIndex={-1}>
          {typeof window !== "undefined" && !window.electronAPI && (
            <div className={styles.topTools}>
              <LanguageSwitcher />
            </div>
          )}
          <UpdateBanner />
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/showcase/home" element={<Home mockData={showcaseMetrics} />} />
            <Route path="/generate" element={<Generate />} />
            <Route path="/analysis" element={<Analysis />} />
            <Route path="/config" element={<Config />} />
            <Route path="/providers" element={<Providers />} />
            <Route path="/login" element={<Login />} />
            <Route path="/organization" element={<Organization />} />
            <Route path="/help" element={<Help />} />
            <Route path="/terms" element={<Terms />} />
          </Routes>
        </main>
      </div>
      <DonationCard open={donationOpen} onClose={() => setDonationOpen(false)} />
    </div>
  );
}

export default App;
