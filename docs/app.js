// ===== Programme du site (JavaScript) =====
// Le site lit le fichier data/site_data.json créé par : python -m web.export_site_data

const OUTILS = ["Gable", "Data Mesh Manager", "Schemathesis", "OpenDataContract", "JSON Schema", "Protobuf"];
const NOMS_SOURCES = { github_release: "Version GitHub", rss: "Blog", hackernews: "Hacker News", arxiv: "arXiv" };
let articles = [];

const el = id => document.getElementById(id);

// Écrit une date en français (ex : 18 déc. 2026)
function date(d) {
  if (!d) return "date inconnue";
  return new Date(d).toLocaleDateString("fr-FR", { day: "numeric", month: "short", year: "numeric" });
}

// Évite d'afficher du HTML venant d'Internet (sécurité)
function securise(texte) {
  return String(texte || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

// N'accepte que les liens http(s)
function lien(url) { return /^https?:\/\//.test(url) ? url : "#"; }

// Compte les articles qui parlent d'un outil (dans la colonne "outil" ou dans le texte)
function mentions(outil, liste) {
  const mot = outil.toLowerCase();
  return liste.filter(a => a.tool === outil || (a.title + " " + a.text).toLowerCase().includes(mot)).length;
}

// Affiche la liste d'articles selon la recherche et les filtres choisis
function afficherListe() {
  const mot = el("recherche").value.trim().toLowerCase();
  const categorie = el("categorie").value;
  const outil = el("outil").value;
  const source = el("source").value;

  const resultats = articles.filter(a => {
    const texte = (a.title + " " + a.text + " " + (a.author || "") + " " + (a.tool || "") + " " + a.source_name).toLowerCase();
    return (categorie === "" ? a.category !== "Hors sujet" : a.category === categorie)
        && (outil === "" || a.tool === outil)
        && (source === "" || a.source_type === source)
        && (mot === "" || texte.includes(mot));
  });

  el("compteur").textContent = resultats.length + " résultat(s)" + (resultats.length > 60 ? " – les 60 plus récents sont affichés" : "");
  if (resultats.length === 0) {
    el("liste").innerHTML = "<p>Aucun résultat. Essayez un autre mot ou retirez un filtre.</p>";
    return;
  }
  el("liste").innerHTML = resultats.slice(0, 60).map(a => {
    const resume = a.text.length > 250 ? a.text.slice(0, 250) + "…" : a.text;
    return `<div class="article">
      <div class="info">${securise(NOMS_SOURCES[a.source_type] || a.source_type)} – ${securise(a.source_name)} – ${date(a.published_at)}
        <span class="badge">${securise(a.category)}</span>${a.tool ? '<span class="badge">' + securise(a.tool) + "</span>" : ""}</div>
      <h3><a href="${securise(lien(a.url))}" target="_blank" rel="noopener">${securise(a.title)}</a></h3>
      ${resume ? "<p>" + securise(resume) + "</p>" : ""}
    </div>`;
  }).join("");
}

// Programme principal
async function demarrer() {
  let donnees;
  try {
    const reponse = await fetch("data/site_data.json");
    if (!reponse.ok) throw new Error("fichier introuvable");
    donnees = await reponse.json();
  } catch (erreur) {
    el("message").innerHTML = '<div class="erreur"><b>Données introuvables.</b> Lancez <code>python -m web.export_site_data</code> puis ouvrez le site avec <code>python -m http.server</code> (dans le dossier docs).</div>';
    return;
  }

  // Du plus récent au plus ancien
  articles = donnees.items.sort((a, b) => (b.published_at || "").localeCompare(a.published_at || ""));
  const versions = articles.filter(a => a.source_type === "github_release");
  const datees = articles.filter(a => a.published_at);

  // "7 derniers jours" = les 7 jours avant l'article le plus récent
  const derniere = datees.length ? new Date(datees[0].published_at) : new Date();
  const jour = 24 * 3600 * 1000;
  const semaine = datees.filter(a => new Date(a.published_at) >= new Date(derniere - 7 * jour));

  // Bandeau : version la plus récente
  if (versions.length) {
    const v = versions[0];
    el("derniere-version").innerHTML = `<div class="alerte"><b>Dernière version :</b> ${securise(v.tool || v.source_name)} –
      <a href="${securise(lien(v.url))}" target="_blank" rel="noopener">${securise(v.title)}</a> (${date(v.published_at)})</div>`;
  }

  // Les 4 chiffres
  const nbSources = new Set(articles.map(a => a.source_name)).size;
  const chiffres = [[articles.length, "éléments suivis"], [semaine.length, "sur les 7 derniers jours"], [versions.length, "versions d’outils"], [nbSources, "sources"]];
  el("stats").innerHTML = chiffres.map(c => `<div class="stat"><b>${c[0]}</b>${c[1]}</div>`).join("");

  // Tableau comparatif des outils
  el("outils").innerHTML = OUTILS.map(o => {
    const v = versions.find(a => a.tool === o);
    return `<tr><td><b>${securise(o)}</b></td>
      <td>${v ? '<a href="' + securise(lien(v.url)) + '" target="_blank" rel="noopener">' + securise(v.title) + "</a>" : "–"}</td>
      <td>${v ? date(v.published_at) : "–"}</td>
      <td>${mentions(o, articles)}</td><td>${mentions(o, semaine)}</td></tr>`;
  }).join("");

  // Alertes (créées par la base de données de la camarade)
  el("alertes").innerHTML = donnees.alerts.length
    ? donnees.alerts.slice(0, 8).map(a => `<div class="ligne-alerte"><span class="badge">${securise(a.rule_name)}</span>
        <a href="${securise(lien(a.url))}" target="_blank" rel="noopener">${securise(a.title)}</a>
        <div class="info">${date(a.triggered_at)}</div></div>`).join("")
    : "<p>Aucune alerte pour le moment.</p>";

  // Listes déroulantes de filtres
  [...new Set(articles.map(a => a.category))].sort().forEach(c => el("categorie").insertAdjacentHTML("beforeend", "<option>" + securise(c) + "</option>"));
  OUTILS.forEach(o => el("outil").insertAdjacentHTML("beforeend", "<option>" + securise(o) + "</option>"));
  ["recherche", "categorie", "outil", "source"].forEach(id => el(id).addEventListener("input", afficherListe));

  el("pied").textContent = "Projet de veille sur les data contracts – données générées le " + date(donnees.generated_at) + ".";
  afficherListe();
}
demarrer();