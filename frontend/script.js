
// Données fictives pour tester l'interface
const livres = [
    {
        titre: "La forêt mystérieuse",
        categorie: "Fantastique",
        prix: 18.50,
        note: 5
    },
    {
        titre: "Voyage sur Mars",
        categorie: "Science-fiction",
        prix: 32.00,
        note: 4
    },
    {
        titre: "Un amour à Paris",
        categorie: "Romance",
        prix: 12.90,
        note: 3
    },
    {
        titre: "Le dernier royaume",
        categorie: "Fantastique",
        prix: 24.90,
        note: 4
    },
    {
        titre: "Le secret du manoir",
        categorie: "Policier",
        prix: 15.50,
        note: 5
    },
    {
        titre: "Au-delà des étoiles",
        categorie: "Science-fiction",
        prix: 29.90,
        note: 5
    }
];

// Récupération des éléments HTML
const listeLivres = document.getElementById("liste-livres");
const nombreResultats = document.getElementById("nombre-resultats");
const recherche = document.getElementById("recherche");
const categorie = document.getElementById("categorie");
const prix = document.getElementById("prix");
const note = document.getElementById("note");
const formulaire = document.getElementById("form-recherche");
const reinitialiser = document.getElementById("reinitialiser");

// Remplir automatiquement les catégories
function chargerCategories() {
    const categories = [...new Set(
        livres.map(livre => livre.categorie)
    )].sort();

    categories.forEach(nom => {
        const option = document.createElement("option");
        option.value = nom;
        option.textContent = nom;
        categorie.appendChild(option);
    });
}

// Afficher les livres
function afficherLivres(resultats) {
    listeLivres.innerHTML = "";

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

        carte.innerHTML = `
            <div class="couverture">📖</div>
            <h3>${livre.titre}</h3>
            <p class="categorie">${livre.categorie}</p>
            <p class="note">
                ${"★".repeat(livre.note)}
                ${"☆".repeat(5 - livre.note)}
            </p>
            <p class="prix">
                ${livre.prix.toFixed(2)} £
            </p>
        `;

        listeLivres.appendChild(carte);
    });
}

// Rechercher et filtrer les livres
function filtrerLivres() {
    const motCle = recherche.value.trim().toLowerCase();
    const categorieChoisie = categorie.value;
    const prixMaximum = prix.value === ""
        ? Infinity
        : Number(prix.value);
    const noteMinimum = Number(note.value);

    const resultats = livres.filter(livre => {

        const titreValide =
            livre.titre.toLowerCase().includes(motCle) ||
            livre.categorie.toLowerCase().includes(motCle);

        const categorieValide =
            categorieChoisie === "" ||
            livre.categorie === categorieChoisie;

        const prixValide = livre.prix <= prixMaximum;

        const noteValide = livre.note >= noteMinimum;

        return titreValide &&
               categorieValide &&
               prixValide &&
               noteValide;
    });

    afficherLivres(resultats);
}

// Bouton de recherche
formulaire.addEventListener("submit", evenement => {
    evenement.preventDefault();
    filtrerLivres();
});

// Mise à jour automatique des résultats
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

    afficherLivres(livres);
});

// Initialisation de la page
chargerCategories();
afficherLivres(livres);
