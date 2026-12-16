const API_URL = new URLSearchParams(location.search).get("api");

const SERBIA_CENTER = [44.0165, 21.0059];
const INITIAL_ZOOM = 7;

const status = document.querySelector("#status");
const searchForm = document.querySelector("#search");
const townInput = document.querySelector("#town");

const map = L.map("map").setView(SERBIA_CENTER, INITIAL_ZOOM);

L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap contributors",
}).addTo(map);

const markers = L.layerGroup().addTo(map);

const displayValue = (value) => {
    if (value === null || value === undefined ||
        String(value).trim() === "") {
        return "N/A";
    }

    return String(value).trim();
};

const verificationStatus = (value) => {
    if (value === true) {
        return "Da";
    }

    if (value === false) {
        return "Ne";
    }

    return "N/A";
};

const popupFor = (charger) => {
    const container = document.createElement("div");

    const title = document.createElement("h3");
    title.textContent = displayValue(charger.title);
    container.appendChild(title);

    const fields = [
        ["Adresa", charger.addressLine1],
        ["Grad", charger.townRaw || charger.town],
        ["Poštanski broj", charger.postcode],
        ["Broj priključaka", charger.numberOfPoints],
        ["Verifikovan", verificationStatus(charger.isRecentlyVerified)],
        ["ID punjača", charger.chargerId],
    ];

    for (const [label, value] of fields) {
        const row = document.createElement("div");

        const labelElement = document.createElement("strong");
        labelElement.textContent = `${label}: `;

        const valueElement = document.createElement("span");
        valueElement.textContent = displayValue(value);

        row.append(labelElement, valueElement);
        container.appendChild(row);
    }

    return container;
};

const showChargers = (data) => {
    markers.clearLayers();

    const coordinates = [];

    for (const charger of data.chargers) {
        const position = [
            charger.latitude,
            charger.longitude
        ];

        L.marker(position)
            .bindPopup(popupFor(charger))
            .addTo(markers);

        coordinates.push(position);
    }

    if (coordinates.length === 0) {
        status.textContent = "Nema pronađenih punjača.";
        map.setView(SERBIA_CENTER, INITIAL_ZOOM);
        return;
    }

    map.fitBounds(coordinates, {
        padding: [40, 40],
        maxZoom: 15,
    });

    status.textContent = `Prikazano ${data.count} punjača`;
};

const loadChargers = async (town) => {
    if (!API_URL) {
        status.textContent = "API adresa nije podešena.";
        return;
    }

    if (!town.trim()) {
        status.textContent = "Unesite naziv grada.";
        return;
    }

    status.textContent = "Učitavanje punjača...";

    const url = new URL(`${API_URL}/chargers`);
    url.searchParams.set("town", town);

    const response = await fetch(url);
    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.message || "Greška prilikom pretrage.");
    }

    showChargers(data);
};

searchForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    try {
        await loadChargers(townInput.value);
    } catch (error) {
        status.textContent = `Greška: ${error.message}`;
        console.error(error);
    }
});

if (!API_URL) {
    status.textContent = "API adresa nije podešena.";
}