import { Routes, Route, NavLink } from "react-router-dom";
import { Home } from "./pages/Home";
import { Config } from "./pages/Config";
import { Providers } from "./pages/Providers";
import { Dependencies } from "./pages/Dependencies";
import { Login } from "./pages/Login";
import { Organization } from "./pages/Organization";
import styles from "./App.module.css";

function App() {
  return (
    <div className={styles.layout}>
      <a href="#main" className={styles.skipLink}>
        Pular para o conteúdo
      </a>
      <nav className={styles.nav} aria-label="Navegação principal">
        <NavLink to="/" className={({ isActive }) => (isActive ? styles.navActive : "")} end>
          Gerar documentação
        </NavLink>
        <NavLink to="/config" className={({ isActive }) => (isActive ? styles.navActive : "")}>
          Configurações
        </NavLink>
        <NavLink to="/providers" className={({ isActive }) => (isActive ? styles.navActive : "")}>
          Provedores de IA
        </NavLink>
        <NavLink to="/dependencies" className={({ isActive }) => (isActive ? styles.navActive : "")}>
          Dependências
        </NavLink>
        <NavLink to="/organization" className={({ isActive }) => (isActive ? styles.navActive : "")}>
          Minha organização
        </NavLink>
      </nav>
      <main id="main" className={styles.main} tabIndex={-1}>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/config" element={<Config />} />
          <Route path="/providers" element={<Providers />} />
          <Route path="/dependencies" element={<Dependencies />} />
          <Route path="/login" element={<Login />} />
          <Route path="/organization" element={<Organization />} />
        </Routes>
      </main>
    </div>
  );
}

export default App;
