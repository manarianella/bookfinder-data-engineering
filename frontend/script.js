
// Adresse de notre API
const API_URL = "http://localhost:8001";

// Récupération des éléments HTML
const listeLivres = document.getElementById("liste-livres");
const nombreResultats = document.getElementById("nombre-resultats");
const recherche = document.getElementById("recherche");
const categorie = document.getElementById("categorie");
const prix = document.getElementById("prix");
const note = document.getElementById("note");
const formulaire = document.getElementById("form-recherche");
const reinitialiser = document.getElementById("reinitialiser");

// Récupérer les livres depuis FastAPI


async function recupererLivres(
    motCle = "",
    categorieChoisie = "",
    prixMaximum = "",
    noteMinimum = 0
) {
    const parametres = new URLSearchParams();

    parametres.set("q", motCle);
    parametres.set("categorie", categorieChoisie);
    parametres.set("note_min", noteMinimum);

    if (prixMaximum !== "") {
        parametres.set("prix_max", prixMaximum);
    }

    const url = `${API_URL}/search?${parametres.toString()}`;

    const reponse = await fetch(url);

    if (!reponse.ok) {
        throw new Error("Erreur de communication avec l'API");
    }

    return await reponse.json();
}


// Liste de toutes les catégories du catalogue
let toutesCategories = [];

async function chargerCategories() {
    const donnees = await recupererLivres();

    toutesCategories = Object.keys(donnees.categories).sort();

    actualiserCategories(donnees.categories);
}

// Afficher les catégories avec leurs compteurs
function actualiserCategories(compteurs) {
    const selection = categorie.value;

    categorie.replaceChildren();

    const total = Object.values(compteurs).reduce(
        (somme, nombre) => somme + nombre, 0
    );

    const optionToutes = document.createElement("option");
    optionToutes.value = "";
    optionToutes.textContent = `Toutes les catégories (${total})`;

    categorie.appendChild(optionToutes);

    toutesCategories.forEach(nom => {
        const option = document.createElement("option");

        option.value = nom;
        option.textContent = `${nom} (${compteurs[nom] || 0})`;

        categorie.appendChild(option);
    });

    categorie.value = selection;
}


// Afficher les résultats
function afficherLivres(resultats) {
    listeLivres.replaceChildren();

    nombreResultats.textContent =
        `${resultats.length} livre(s) trouvé(s)`;

    if (resultats.length === 0) {
        listeLivres.textContent =
            "Aucun livre ne correspond à votre recherche.";
        return;
    }

    resultats.forEach(livre => {
        const carte = document.createElement("article");
        carte.className = "livre";

        const couverture = document.createElement("div");
        couverture.className = "couverture";
        couverture.textContent = "📖";

        const titre = document.createElement("h3");
        titre.textContent = livre.titre;

        const genre = document.createElement("p");
        genre.className = "categorie";
        genre.textContent = livre.categorie;

        const evaluation = document.createElement("p");
        evaluation.className = "note";
        evaluation.textContent =
            "★".repeat(livre.note) +
            "☆".repeat(5 - livre.note);

        const tarif = document.createElement("p");
        tarif.className = "prix";
        tarif.textContent = `${livre.prix.toFixed(2)} £`;

        carte.append(couverture, titre, genre, evaluation, tarif);
        listeLivres.appendChild(carte);
    });
}

// Rechercher et filtrer les livres
let numeroRecherche = 0;



async function filtrerLivres() {
    const numero = ++numeroRecherche;

    try {
        nombreResultats.textContent = "Chargement...";

        const donnees = await recupererLivres(
            recherche.value.trim(),
            categorie.value,
            prix.value,
            Number(note.value)
        );

        if (numero === numeroRecherche) {
            afficherLivres(donnees.resultats);

            actualiserCategories(donnees.categories);
        }

    } catch (erreur) {
        if (numero !== numeroRecherche) return;

        console.error(erreur);

        nombreResultats.textContent = "Erreur de connexion";

        listeLivres.textContent =
            "Impossible de récupérer les livres.";
    }
}



// Bouton de recherche
formulaire.addEventListener("submit", evenement => {
    evenement.preventDefault();
    filtrerLivres();
});

// Mise à jour des résultats
recherche.addEventListener("input", filtrerLivres);
categorie.addEventListener("change", filtrerLivres);
prix.addEventListener("input", filtrerLivres);
note.addEventListener("change", filtrerLivres);

// Réinitialisation des filtres
reinitialiser.addEventListener("click", () => {
    recherche.value = "";
    categorie.value = "";
    prix.value = "";
    note.value = "0";

    filtrerLivres();
});

// Initialisation du site
async function initialiser() {
    try {
        await chargerCategories();
        await filtrerLivres();
    } catch (erreur) {
        console.error(erreur);
        nombreResultats.textContent = "Erreur de connexion";
        listeLivres.textContent =
            "Impossible de joindre l'API BookFinder.";
    }
}

initialiser();
