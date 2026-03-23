import type { CSSProperties } from "react";
import type { Language } from "../i18n";
import { publicAsset } from "../lib/public-asset";

const pbiImg = (n: 1 | 2 | 3 | 4) => publicAsset(`pbi-ajuda-0${n}.png`);

const helpImgStyle: CSSProperties = {
  maxWidth: "100%",
  height: "auto",
  display: "block",
  borderRadius: 8,
  border: "1px solid var(--border, #e2e8f0)",
};

export function PbiDesktopHelpContent({ language }: { language: Language }) {
  if (language === "pt-BR") {
    return (
      <>
        <p>
          Para encontrar o caminho do <strong>Power BI Desktop</strong> no Windows, siga os passos abaixo.
        </p>
        <p>
          1. Abra o aplicativo Power BI Desktop (pode ser apenas o app em branco, como se fosse criar um novo arquivo).
        </p>
        <p>
          <img style={helpImgStyle} src={pbiImg(1)} alt="Power BI Desktop aberto com um novo relatório em branco" />
        </p>
        <p>
          2. Em seguida, abra o <strong>Gerenciador de Tarefas</strong> (atalho{" "}
          <code>CTRL + SHIFT + ESC</code> ou clique com o botão direito na barra de tarefas e escolha{" "}
          <strong>Gerenciador de Tarefas</strong>).
        </p>
        <p>
          <img style={helpImgStyle} src={pbiImg(2)} alt="Tela do Gerenciador de Tarefas destacando o Power BI Desktop" />
        </p>
        <p>
          3. Procure o processo do <strong>Power BI Desktop</strong>, expanda-o, localize o item que corresponde ao
          relatório aberto (por exemplo, um arquivo chamado &quot;Sem Título&quot;) e clique com o botão direito nele,
          escolhendo <strong>Abrir local do arquivo</strong>.
        </p>
        <p>
          <img style={helpImgStyle} src={pbiImg(3)} alt="Menu de contexto do processo do relatório no Gerenciador de Tarefas" />
        </p>
        <p>
          4. Será aberta uma pasta do Windows com o arquivo <code>PBIDesktop.exe</code> selecionado. Clique com o botão
          direito sobre ele e escolha <strong>Copiar como caminho</strong>.
        </p>
        <p>
          <img style={helpImgStyle} src={pbiImg(4)} alt="Opção Copiar como caminho sobre o arquivo PBIDesktop.exe" />
        </p>
        <p>
          Por fim, informe esse caminho copiado no campo <strong>Power BI Desktop</strong> na tela de Configurações do
          aplicativo.
        </p>
      </>
    );
  }

  if (language === "en") {
    return (
      <>
        <p>
          To find the path of <strong>Power BI Desktop</strong> on Windows, follow the steps below.
        </p>
        <p>1. Open Power BI Desktop (a blank report is enough).</p>
        <p>
          <img style={helpImgStyle} src={pbiImg(1)} alt="Power BI Desktop open with a new blank report" />
        </p>
        <p>
          2. Open <strong>Task Manager</strong> (shortcut <code>CTRL + SHIFT + ESC</code> or right-click the taskbar and
          choose <strong>Task Manager</strong>).
        </p>
        <p>
          <img style={helpImgStyle} src={pbiImg(2)} alt="Task Manager screen highlighting Power BI Desktop" />
        </p>
        <p>
          3. Find the <strong>Power BI Desktop</strong> process, expand it, locate the item that matches the open
          report (for example, a file named &quot;Untitled&quot;), right-click it and choose{" "}
          <strong>Open file location</strong>.
        </p>
        <p>
          <img style={helpImgStyle} src={pbiImg(3)} alt="Context menu of the report process in Task Manager" />
        </p>
        <p>
          4. A Windows folder will open with <code>PBIDesktop.exe</code> selected. Right-click it and choose{" "}
          <strong>Copy as path</strong>.
        </p>
        <p>
          <img style={helpImgStyle} src={pbiImg(4)} alt="Copy as path option on PBIDesktop.exe file" />
        </p>
        <p>
          Finally, paste this full path into the <strong>Power BI Desktop</strong> field on the Settings screen.
        </p>
      </>
    );
  }

  return (
    <>
      <p>
        Para encontrar la ruta de <strong>Power BI Desktop</strong> en Windows, sigue los pasos a continuación.
      </p>
      <p>1. Abre Power BI Desktop (puede ser un informe en blanco).</p>
      <p>
        <img style={helpImgStyle} src={pbiImg(1)} alt="Power BI Desktop abierto con un nuevo informe en blanco" />
      </p>
      <p>
        2. Abre el <strong>Administrador de tareas</strong> (atajo <code>CTRL + SHIFT + ESC</code> o haz clic derecho en
        la barra de tareas y elige <strong>Administrador de tareas</strong>).
      </p>
      <p>
        <img style={helpImgStyle} src={pbiImg(2)} alt="Pantalla del Administrador de tareas destacando Power BI Desktop" />
      </p>
      <p>
        3. Busca el proceso de <strong>Power BI Desktop</strong>, expándelo, localiza el elemento que corresponde al
        informe abierto (por ejemplo, un archivo llamado &quot;Sin título&quot;) y haz clic derecho sobre él, eligiendo{" "}
        <strong>Abrir ubicación del archivo</strong>.
      </p>
      <p>
        <img style={helpImgStyle} src={pbiImg(3)} alt="Menú contextual del proceso del informe en el Administrador de tareas" />
      </p>
      <p>
        4. Se abrirá una carpeta de Windows con el archivo <code>PBIDesktop.exe</code> seleccionado. Haz clic derecho
        sobre él y elige <strong>Copiar como ruta de acceso</strong>.
      </p>
      <p>
        <img style={helpImgStyle} src={pbiImg(4)} alt="Opción Copiar como ruta de acceso sobre el archivo PBIDesktop.exe" />
      </p>
      <p>
        Finalmente, pega esta ruta en el campo <strong>Power BI Desktop</strong> en la pantalla de Configuración.
      </p>
    </>
  );
}
