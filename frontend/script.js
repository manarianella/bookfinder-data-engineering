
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

        if (livre.image) {
            const image = document.createElement("img");

            image.src = livre.image;
            image.alt = `Couverture de ${livre.titre}`;
            image.loading = "lazy";

            image.addEventListener("error", () => {
                couverture.textContent = "📖";
            });

            couverture.appendChild(image);
        } else {
            couverture.textContent = "📖";
        }

        const titre = document.createElement("h3");
        if (livre.highlight?.titre?.length > 0) {
            afficherSurlignage(titre, livre.highlight.titre[0]);
        } else {
            titre.textContent = livre.titre;
        }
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
        ajouterBoutonSimilaires(carte, livre);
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


// ==========================================
// Autocomplétion des recherches
// ==========================================

const zoneSuggestions = document.getElementById("suggestions");

let delaiSuggestions;
let numeroSuggestion = 0;

// Masquer les suggestions
function masquerSuggestions() {
    clearTimeout(delaiSuggestions);
    numeroSuggestion++;
    zoneSuggestions.hidden = true;
    zoneSuggestions.replaceChildren();
}

// Récupérer les suggestions depuis FastAPI
async function recupererSuggestions() {

    const motCle = recherche.value.trim();
    const numero = ++numeroSuggestion;

    if (motCle.length < 2) {
        masquerSuggestions();
        return;
    }

    try {
        const reponse = await fetch(
            `${API_URL}/suggest?q=${encodeURIComponent(motCle)}`
        );

        if (!reponse.ok) {
            throw new Error("Erreur des suggestions");
        }

        const donnees = await reponse.json();

        if (numero !== numeroSuggestion) {
            return;
        }

        zoneSuggestions.replaceChildren();

        donnees.suggestions.forEach(titre => {

            const bouton = document.createElement("button");

            bouton.type = "button";
            bouton.className = "suggestion";
            bouton.textContent = titre;

            bouton.addEventListener("click", () => {
                recherche.value = titre;
                masquerSuggestions();
                filtrerLivres();
            });

            zoneSuggestions.appendChild(bouton);
        });

        zoneSuggestions.hidden =
            donnees.suggestions.length === 0;

    } catch (erreur) {
        if (numero === numeroSuggestion) {
            console.error(erreur);
            masquerSuggestions();
        }
    }
}

// Attendre 300 ms après la saisie
recherche.addEventListener("input", () => {
    masquerSuggestions();

    if (recherche.value.trim().length >= 2) {
        delaiSuggestions = setTimeout(
            recupererSuggestions,
            300
        );
    }
});

// Masquer les suggestions après une recherche
document.getElementById("form-recherche")
    .addEventListener("submit", masquerSuggestions);

// Masquer les suggestions lors de la réinitialisation
document.getElementById("reinitialiser")
    .addEventListener("click", masquerSuggestions);

// Fermer les suggestions en cliquant ailleurs
document.addEventListener("click", evenement => {
    if (
        evenement.target !== recherche &&
        !zoneSuggestions.contains(evenement.target)
    ) {
        masquerSuggestions();
    }
});


function afficherSurlignage(element, texte) {
    const morceaux = texte.split(/(<mark>|<\/mark>)/g);

    let surligner = false;

    element.replaceChildren();

    morceaux.forEach(morceau => {
        if (morceau === "<mark>") {
            surligner = true;
        } else if (morceau === "</mark>") {
            surligner = false;
        } else {
            const decodeur = document.createElement("textarea");
            decodeur.innerHTML = morceau;

            if (surligner) {
                const mark = document.createElement("mark");
                mark.textContent = decodeur.value;
                element.appendChild(mark);
            } else {
                element.appendChild(
                    document.createTextNode(decodeur.value)
                );
            }
        }
    });
}


// ==========================================
// Recommandation de livres similaires
// ==========================================

async function afficherLivresSimilaires(livre, zone) {

    zone.hidden = false;
    zone.textContent = "Chargement...";

    try {
        const reponse = await fetch(
            `${API_URL}/similar?titre=${encodeURIComponent(livre.titre)}`
        );

        if (!reponse.ok) {
            throw new Error("Erreur de récupération");
        }

        const donnees = await reponse.json();

        zone.replaceChildren();

        const titreSection = document.createElement("h4");
        titreSection.textContent = "Livres similaires";
        zone.appendChild(titreSection);

        if (donnees.resultats.length === 0) {
            const message = document.createElement("p");
            message.textContent = "Aucun livre similaire trouvé.";
            zone.appendChild(message);
            return;
        }

        donnees.resultats.forEach(similaire => {

            const bloc = document.createElement("div");
            bloc.className = "livre-similaire";

            const titre = document.createElement("strong");
            titre.textContent = similaire.titre;

            const categorie = document.createElement("p");
            categorie.textContent = similaire.categorie;

            const prix = document.createElement("p");
            prix.textContent = typeof similaire.prix === "number"
                ? `${similaire.prix.toFixed(2)} £`
                : "Prix indisponible";

            bloc.appendChild(titre);
            bloc.appendChild(categorie);
            bloc.appendChild(prix);

            zone.appendChild(bloc);
        });

    } catch (erreur) {
        console.error(erreur);
        zone.textContent =
            "Impossible de récupérer les livres similaires.";
    }
}

function ajouterBoutonSimilaires(carte, livre) {

    const bouton = document.createElement("button");

    bouton.type = "button";
    bouton.className = "bouton-similaires";
    bouton.textContent = "Voir les livres similaires";

    const zone = document.createElement("div");

    zone.className = "zone-similaires";
    zone.hidden = true;

    bouton.addEventListener("click", async () => {

        if (!zone.hidden) {
            zone.hidden = true;
            bouton.textContent = "Voir les livres similaires";
            return;
        }

        bouton.textContent = "Masquer les livres similaires";

        await afficherLivresSimilaires(livre, zone);
    });

    carte.appendChild(bouton);
    carte.appendChild(zone);
}




