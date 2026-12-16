const api = new URLSearchParams(location.search).get("api");
const element = id => document.getElementById(id);
const cities = element("cities");
const town = element("town");
const results = element("results");
const message = element("status");
const verified = element("verified");
const minimum = element("minimum");
const map = L.map("map", { zoomControl: false, zoomAnimation: false }).setView([44.02, 21], 7);
L.control.zoom({position: "topright"}).addTo(map);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
}).addTo(map);

const bolt = '<svg width="20" height="23" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M14 1 3 14h8l-1 9 11-14h-8z"/></svg>';
const markers = L.markerClusterGroup ? L.markerClusterGroup({
    animate: false, maxClusterRadius: 44,
    showCoverageOnHover: false,
    iconCreateFunction: group => L.divIcon({
        className: "group", iconSize: [40, 40], html: String(group.getChildCount())
    })
}) : L.featureGroup();
markers.addTo(map);

let current = [];
let requestId = 0;
const names = new Map();

function text(tag, value, className = "") {
    const node = document.createElement(tag);
    node.textContent = String(value ?? "").trim() || "N/A";
    node.className = className;
    return node;
}

function cityLabel(key) {
    return names.get(key) || key?.replace(/(^|\s)\S/g, s => s.toUpperCase()) || "N/A";
}

function formatTime(value) {
    const date = new Date(value);
    return !value || isNaN(date) ? "N/A" : date.toLocaleString("sr-Latn-RS", {
        day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit"
    });
}

function buildMenu(items) {
    const counts = new Map();
    names.clear();
    for (const c of items) {
        const key = c.town || "_missing";
        counts.set(key, (counts.get(key) || 0) + 1);
        if (c.townLabel) names.set(key, c.townLabel);
        if (c.district) {
            counts.set(c.district, (counts.get(c.district) || 0) + 1);
            names.set(c.district, c.districtLabel);
        }
    }
    names.set("_missing", "Bez grada");
    cities.replaceChildren(new Option("Cela Srbija (" + items.length + ")", ""));
    const keys = [...counts.keys()].sort((a,b) => cityLabel(a).localeCompare(cityLabel(b), "sr-Latn"));
    for (const key of keys) {
        cities.add(new Option(cityLabel(key) + " (" + counts.get(key) + ")", key));
    }
    const latest = items.map(c => c.syncedAt).filter(Boolean).sort().at(-1);
    element("updated").textContent = latest ? "Sinhronizacija " + formatTime(latest) : "";
}

function locationName(c) {
    const city = c.townLabel || cityLabel(c.town);
    return c.districtLabel ? city + " · " + c.districtLabel : city;
}

function price(value) {
    return /^(free|free of charge|besplatno)[.!]?$/i.test(String(value).trim())
        ? "Besplatno" : value;
}

function popup(c) {
    const box = document.createElement("div");
    box.append(text("h2", c.title));
    const fields = [
        ["Adresa", c.addressLine1],
        ["Grad", locationName(c)],
        ["Poštanski broj", c.postcode],
        ["Broj priključaka", c.numberOfPoints],
        ["Verifikovan", c.isRecentlyVerified == null ? "N/A" : c.isRecentlyVerified ? "Da" : "Ne"],
        ["Snaga", c.powerKW?.length ? c.powerKW.join(" / ") + " kW" : null],
        ["Cena (OCM)", price(c.usageCost)],
        ["ID punjača", c.chargerId]
    ];
    for (const [label, value] of fields) {
        const row = document.createElement("div");
        row.append(text("strong", label + ":"), " ", text("span", value));
        box.append(row);
    }
    const link = text("a", "Navigacija u Google Maps ↗");
    link.href = "https://www.google.com/maps/dir/?api=1&destination=" +
        encodeURIComponent(c.latitude + "," + c.longitude);
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    box.append(link);
    return box;
}

function addStation(c) {
    const color = c.isRecentlyVerified ? "" : " other";
    const marker = L.marker([c.latitude, c.longitude], {
        title: c.title || "Punjač",
        icon: L.divIcon({ className: "pin" + color, html: bolt, iconSize: [32,32] })
    }).bindPopup(() => popup(c), {maxHeight: 235, maxWidth: 250});
    markers.addLayer(marker);

    const card = document.createElement("button");
    card.className = "station";
    const icon = document.createElement("div");
    icon.className = "symbol" + color;
    icon.innerHTML = bolt;
    const info = document.createElement("div");
    info.append(text("strong", c.title),
        text("span", [c.addressLine1, locationName(c)].filter(Boolean).join(", ")),
        text("span", "Priključci: " + (c.numberOfPoints ?? "N/A") +
            (c.powerKW?.length ? " · do " + Math.max(...c.powerKW) + " kW" : ""), "meta"));
    card.append(icon, info, text("b", "›"));
    marker.on("popupopen", () => {
        card.classList.add("selected");
        if (innerWidth > 760) card.scrollIntoView({block:"nearest"});
    });
    marker.on("popupclose", () => card.classList.remove("selected"));
    card.onclick = () => {
        if (innerWidth <= 760) element("map").scrollIntoView({block:"center"});
        if (markers.zoomToShowLayer) markers.zoomToShowLayer(marker, () => marker.openPopup());
        else marker.openPopup();
    };
    results.append(card);
}

function fit() {
    const bounds = markers.getBounds();
    if (bounds.isValid()) map.fitBounds(bounds, {animate: false, padding: [44, 52], maxZoom: 15});
    else map.setView([44.02, 21], 7);
}

function render() {
    const visible = current.filter(c => (!verified.checked || c.isRecentlyVerified) &&
        Number(c.numberOfPoints ?? 0) >= Number(minimum.value));
    markers.clearLayers();
    results.replaceChildren();
    visible.forEach(addStation);
    results.scrollTop = 0;
    fit();
    message.textContent = visible.length ? "Prikazano " + visible.length + " od " +
        current.length + " · Verifikovano " + visible.filter(c => c.isRecentlyVerified).length :
        "Prikazano 0 od " + current.length + " · Nema rezultata.";
}

async function load(query = "", missing = false) {
    const id = ++requestId;
    message.textContent = "Učitavanje…";
    verified.disabled = minimum.disabled = true;
    try {
        if (!api) throw new Error("Otvori link koji je ispisala skripta start.sh.");
        const url = new URL(api + "/chargers");
        url.searchParams.set(query ? "town" : "all", query || "1");
        const response = await fetch(url);
        const data = await response.json();
        if (id !== requestId) return;
        if (!response.ok) throw new Error(data.message || "Greška pri pretrazi.");
        if (!query) {
            buildMenu(data.chargers);
        }
        cities.value = missing ? "_missing" : data.town || "";
        current = missing ? data.chargers.filter(c => !c.town) : data.chargers;
        current.sort((a,b) => (a.title || "").localeCompare(b.title || "", "sr-Latn"));
        render();
    } catch (error) {
        if (id !== requestId) return;
        current = [];
        markers.clearLayers();
        results.replaceChildren();
        message.textContent = "Greška: " + error.message;
    } finally {
        if (id === requestId) verified.disabled = minimum.disabled = false;
    }
}

element("search").onsubmit = event => {
    event.preventDefault();
    const query = town.value.trim();
    if (!query) {
        town.value = "";
        town.reportValidity();
        return;
    }
    load(query);
};
cities.onchange = () => {
    const missing = cities.value === "_missing";
    const key = missing ? "" : cities.value;
    town.value = key ? cityLabel(key) : "";
    load(key, missing);
};
element("reset").onclick = () => {
    town.value = "";
    verified.checked = false;
    minimum.value = "0";
    load();
};
verified.onchange = minimum.onchange = () => {
    if (current.length) render();
};
element("fit").onclick = fit;
load();
