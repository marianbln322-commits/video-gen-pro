"use strict";

(function () {
  var APP_STARTED_AT = new Date();
  var APP_BOOT_PERF = typeof performance !== "undefined" ? performance.now() : 0;
  var INITIAL_RENDER_LATENCY_MS = 1;
  var hasRenderedOnce = false;
  var lastRenderedPath = null;
  var app = document.getElementById("app");

  var BOOKMAKERS = [
    { id: "mock-quasar-finch", name: "Mock Quasar Finch" },
    { id: "mock-velvet-comet", name: "Mock Velvet Comet" },
    { id: "mock-lantern-lab", name: "Mock Lantern Lab" },
    { id: "mock-copper-heron", name: "Mock Copper Heron" },
    { id: "mock-mosaic-wave", name: "Mock Mosaic Wave" }
  ];

  var SPORT_LABELS = {
    all: "Toate sporturile",
    football: "Football",
    tennis: "Tennis",
    basketball: "Basketball",
    baseball: "Baseball"
  };

  var MARKET_LABELS = {
    h2h: "Head to head",
    "1x2": "1X2",
    draw_no_bet: "Draw no bet",
    double_chance: "Double chance",
    totals: "Total goluri",
    btts: "Ambele echipe marcheaza",
    asian_handicap: "Handicap asiatic",
    game_spread: "Game spread",
    game_total: "Total game-uri",
    set_spread: "Set spread",
    spread: "Spread",
    total: "Total",
    run_line: "Run line"
  };

  function market(type, selections, baseOdds, period, scope, line, mutuallyExclusive, rules) {
    return {
      type: type,
      selections: selections,
      baseOdds: baseOdds,
      period: period,
      scope: scope,
      line: line === undefined ? null : line,
      mutuallyExclusive: mutuallyExclusive !== false,
      rules: rules || []
    };
  }

  var EVENTS = [
    {
      id: "mock-football-local",
      sport: "football",
      competition: "Mock SuperLiga Romania",
      country: "RO",
      home: "Bucharest Falcons",
      away: "Cluj Carpathians",
      startsAt: new Date(APP_STARTED_AT.getTime() + 35 * 60000),
      markets: [
        market("h2h", ["Bucharest Falcons", "Egal", "Cluj Carpathians"], [2.25, 3.35, 3.10], "Meci complet", "Timp regulamentar"),
        market("1x2", ["Bucharest Falcons", "Egal", "Cluj Carpathians"], [2.25, 3.35, 3.10], "Meci complet", "Timp regulamentar"),
        market("draw_no_bet", ["Bucharest Falcons", "Cluj Carpathians"], [1.72, 2.12], "Meci complet", "Timp regulamentar"),
        market("double_chance", ["Bucharest Falcons sau Egal", "Cluj Carpathians sau Egal", "Oricare echipa"], [1.35, 1.54, 1.28], "Meci complet", "Timp regulamentar", null, false, ["Selectiile se suprapun; exclusa din calculul no-vig."]),
        market("totals", ["Peste 2.5", "Sub 2.5"], [1.91, 1.95], "Meci complet", "Timp regulamentar", 2.5),
        market("btts", ["Da", "Nu"], [1.84, 2.02], "Meci complet", "Timp regulamentar"),
        market("asian_handicap", ["Bucharest Falcons -0.5", "Cluj Carpathians +0.5"], [1.98, 1.88], "Meci complet", "Timp regulamentar", -0.5)
      ]
    },
    {
      id: "mock-tennis-local",
      sport: "tennis",
      competition: "Mock ATP Masters 1000",
      country: "Global",
      home: "Andrei Marin",
      away: "Luca Petrescu",
      startsAt: new Date(APP_STARTED_AT.getTime() + 50 * 60000),
      markets: [
        market("h2h", ["Andrei Marin", "Luca Petrescu"], [1.76, 2.16], "Meci complet", "Timp regulamentar"),
        market("game_spread", ["Andrei Marin -2.5", "Luca Petrescu +2.5"], [1.93, 1.93], "Meci complet", "Timp regulamentar", -2.5),
        market("game_total", ["Peste 22.5 game-uri", "Sub 22.5 game-uri"], [1.90, 1.96], "Meci complet", "Timp regulamentar", 22.5),
        market("set_spread", ["Andrei Marin -1.5 seturi", "Luca Petrescu +1.5 seturi"], [2.28, 1.68], "Meci complet", "Timp regulamentar", -1.5, true, ["Retragere: piata anulata", "Walkover: piata anulata"])
      ]
    },
    {
      id: "mock-basketball-local",
      sport: "basketball",
      competition: "Mock NBA",
      country: "US",
      home: "Danube Hoops",
      away: "Transylvania Bears",
      startsAt: new Date(APP_STARTED_AT.getTime() + 65 * 60000),
      markets: [
        market("h2h", ["Danube Hoops", "Transylvania Bears"], [1.65, 2.32], "Joc complet", "Prelungiri incluse", null, true, ["Prelungirile sunt incluse"]),
        market("spread", ["Danube Hoops -4.5", "Transylvania Bears +4.5"], [1.92, 1.94], "Joc complet", "Prelungiri incluse", -4.5, true, ["Prelungirile sunt incluse"]),
        market("total", ["Peste 164.5", "Sub 164.5"], [1.91, 1.95], "Joc complet", "Prelungiri incluse", 164.5, true, ["Prelungirile sunt incluse"])
      ]
    },
    {
      id: "mock-baseball-local",
      sport: "baseball",
      competition: "Mock MLB",
      country: "US",
      home: "Black Sea Waves",
      away: "Carpathian Bats",
      startsAt: new Date(APP_STARTED_AT.getTime() + 80 * 60000),
      markets: [
        market("h2h", ["Black Sea Waves", "Carpathian Bats"], [1.82, 2.08], "Joc complet", "Extra innings incluse", null, true, ["Action: da", "Pitcher nominalizat: nu", "Extra innings incluse"]),
        market("run_line", ["Black Sea Waves -1.5", "Carpathian Bats +1.5"], [2.20, 1.72], "Joc complet", "Extra innings incluse", -1.5, true, ["Action: da", "Pitcher nominalizat: nu", "Extra innings incluse"]),
        market("total", ["Peste 8.5", "Sub 8.5"], [1.94, 1.92], "Joc complet", "Extra innings incluse", 8.5, true, ["Action: da", "Pitcher nominalizat: nu", "Extra innings incluse"])
      ]
    }
  ];

  function escapeHtml(value) {
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function stableHash(value) {
    var hash = 2166136261;
    for (var index = 0; index < value.length; index += 1) {
      hash ^= value.charCodeAt(index);
      hash = Math.imul(hash, 16777619);
    }
    return hash >>> 0;
  }

  function quoteFor(event, marketItem, bookmaker, selectionIndex) {
    var seed = event.id + ":" + marketItem.type + ":" + String(marketItem.line) + ":" + bookmaker.id + ":" + selectionIndex;
    var unit = (stableHash(seed) % 2001) / 1000 - 1;
    return Math.max(1.05, marketItem.baseOdds[selectionIndex] * (1 + unit * 0.04));
  }

  function decimal(value) {
    return Number(value).toFixed(2);
  }

  function formatDate(date) {
    try {
      return new Intl.DateTimeFormat("ro-RO", {
        weekday: "short",
        day: "2-digit",
        month: "short",
        hour: "2-digit",
        minute: "2-digit"
      }).format(date);
    } catch (error) {
      return date.toLocaleString();
    }
  }

  function formatTime(date) {
    try {
      return new Intl.DateTimeFormat("ro-RO", { hour: "2-digit", minute: "2-digit", second: "2-digit" }).format(date);
    } catch (error) {
      return date.toLocaleTimeString();
    }
  }

  function freshnessLabel() {
    var seconds = Math.max(0, Math.floor((Date.now() - APP_STARTED_AT.getTime()) / 1000));
    if (seconds < 60) return "acum " + seconds + " sec";
    return "acum " + Math.floor(seconds / 60) + " min";
  }

  function parseHash() {
    var raw = window.location.hash ? window.location.hash.slice(1) : "/";
    var queryIndex = raw.indexOf("?");
    var rawPath = queryIndex >= 0 ? raw.slice(0, queryIndex) : raw;
    var rawQuery = queryIndex >= 0 ? raw.slice(queryIndex + 1) : "";
    var path = rawPath || "/";
    if (path.charAt(0) !== "/") path = "/" + path;
    if (path.length > 1) path = path.replace(/\/+$/, "");
    return { path: path, query: new URLSearchParams(rawQuery) };
  }

  function safeSport(query) {
    var sport = query.get("sport") || "all";
    return Object.prototype.hasOwnProperty.call(SPORT_LABELS, sport) ? sport : "all";
  }

  function safeWindow(query) {
    return query.get("window") === "today" ? "today" : "24h";
  }

  function safeThreshold(query) {
    var value = query.get("threshold");
    return value === "0" || value === "0.05" ? Number(value) : 0.02;
  }

  function isToday(date) {
    var now = APP_STARTED_AT;
    return date.getFullYear() === now.getFullYear() && date.getMonth() === now.getMonth() && date.getDate() === now.getDate();
  }

  function filteredEvents(sport, windowValue) {
    var end = new Date(APP_STARTED_AT.getTime() + 24 * 60 * 60000);
    return EVENTS.filter(function (event) {
      var sportMatches = sport === "all" || event.sport === sport;
      var timeMatches = windowValue === "today" ? isToday(event.startsAt) : event.startsAt >= APP_STARTED_AT && event.startsAt <= end;
      return sportMatches && timeMatches;
    });
  }

  function normalizedProbabilities(event, marketItem, bookmaker) {
    var implied = marketItem.selections.map(function (_, selectionIndex) {
      return 1 / quoteFor(event, marketItem, bookmaker, selectionIndex);
    });
    var overround = implied.reduce(function (sum, probability) { return sum + probability; }, 0);
    return implied.map(function (probability) { return probability / overround; });
  }

  function calculateOpportunities(threshold) {
    var results = [];
    EVENTS.forEach(function (event) {
      event.markets.forEach(function (marketItem) {
        if (!marketItem.mutuallyExclusive) return;
        var probabilitySets = BOOKMAKERS.map(function (bookmaker) {
          return normalizedProbabilities(event, marketItem, bookmaker);
        });
        BOOKMAKERS.forEach(function (bookmaker, bookmakerIndex) {
          marketItem.selections.forEach(function (selection, selectionIndex) {
            var otherProbabilities = probabilitySets
              .filter(function (_, index) { return index !== bookmakerIndex; })
              .map(function (probabilities) { return probabilities[selectionIndex]; });
            var consensus = otherProbabilities.reduce(function (sum, probability) { return sum + probability; }, 0) / otherProbabilities.length;
            var offeredOdds = quoteFor(event, marketItem, bookmaker, selectionIndex);
            var expectedValue = offeredOdds * consensus - 1;
            var edge = consensus - 1 / offeredOdds;
            if (edge >= threshold) {
              results.push({
                event: event,
                market: marketItem,
                bookmaker: bookmaker,
                selection: selection,
                odds: offeredOdds,
                consensus: consensus,
                fairOdds: 1 / consensus,
                expectedValue: expectedValue,
                edge: edge
              });
            }
          });
        });
      });
    });
    return results.sort(function (left, right) { return right.edge - left.edge; });
  }

  function pageHead(eyebrow, title, description) {
    return '<header class="page-head">' +
      '<div class="page-head-copy"><span class="eyebrow">' + escapeHtml(eyebrow) + '</span>' +
      '<h1 class="page-title">' + escapeHtml(title) + '</h1>' +
      '<p class="page-description">' + escapeHtml(description) + '</p></div>' +
      '<span class="source-stamp">Provider mock local</span></header>';
  }

  function warningNotice() {
    return '<aside class="panel notice notice-danger" role="note">' +
      '<span class="notice-icon" aria-hidden="true">!</span><div>' +
      '<strong>Date integral sintetice - nu sunt pariuri sau recomandari</strong>' +
      '<p>Evenimentele, competitiile, cele cinci case si toate cotele sunt fictive. Nicio disponibilitate regionala sau oferta comerciala reala nu este revendicata. Nu folositi aceasta demonstratie pentru decizii financiare.</p>' +
      '</div></aside>';
  }

  function filtersMarkup(path, sport, windowValue) {
    var windows = [
      { value: "today", label: "Azi" },
      { value: "24h", label: "Urmatoarele 24h" }
    ];
    var sports = ["all", "football", "tennis", "basketball", "baseball"];
    return '<section class="panel filters" aria-label="Filtre evenimente">' +
      '<div class="filter-group"><span class="filter-label">Interval</span><div class="filter-row">' +
      windows.map(function (item) {
        return '<button class="filter-button ' + (windowValue === item.value ? "filter-active" : "") + '" type="button" data-filter-path="' + escapeHtml(path) + '" data-filter-key="window" data-filter-value="' + escapeHtml(item.value) + '" aria-pressed="' + String(windowValue === item.value) + '">' + escapeHtml(item.label) + '</button>';
      }).join("") + '</div></div>' +
      '<div class="filter-group"><span class="filter-label">Sport</span><div class="filter-row">' +
      sports.map(function (value) {
        return '<button class="filter-button ' + (sport === value ? "filter-active" : "") + '" type="button" data-filter-path="' + escapeHtml(path) + '" data-filter-key="sport" data-filter-value="' + escapeHtml(value) + '" aria-pressed="' + String(sport === value) + '">' + escapeHtml(SPORT_LABELS[value]) + '</button>';
      }).join("") + '</div></div></section>';
  }

  function eventsTable(events) {
    if (!events.length) {
      return '<section class="panel state-panel"><span class="state-icon" aria-hidden="true">0</span><div><h2>Niciun eveniment in filtrul curent</h2><p>Setul local este valid, dar niciun eveniment sintetic nu corespunde intervalului si sportului selectate.</p></div></section>';
    }
    var rows = events.map(function (event) {
      return '<tr><td><a class="event-link" href="#/events/' + escapeHtml(event.id) + '">' + escapeHtml(event.home + " vs " + event.away) + '</a><span class="cell-subtitle">' + escapeHtml(event.competition) + '</span></td>' +
        '<td><span class="tag tag-cyan">' + escapeHtml(SPORT_LABELS[event.sport]) + '</span></td>' +
        '<td>' + escapeHtml(formatDate(event.startsAt)) + '</td>' +
        '<td><span class="tag tag-emerald">Programat</span></td>' +
        '<td class="numeric">' + event.markets.length + '</td><td class="numeric">' + BOOKMAKERS.length + '</td></tr>';
    }).join("");
    var cards = events.map(function (event) {
      return '<a class="panel mobile-event-card" href="#/events/' + escapeHtml(event.id) + '"><div class="mobile-event-top"><span class="event-link">' + escapeHtml(event.home + " vs " + event.away) + '</span><span class="tag tag-cyan">' + escapeHtml(SPORT_LABELS[event.sport]) + '</span></div>' +
        '<span class="cell-subtitle">' + escapeHtml(event.competition + " · " + formatDate(event.startsAt)) + '</span><div class="mobile-event-meta"><span class="tag">' + event.markets.length + ' piete</span><span class="tag">' + BOOKMAKERS.length + ' case sintetice</span></div></a>';
    }).join("");
    return '<div class="table-shell desktop-events"><table class="data-table"><thead><tr><th>Eveniment</th><th>Sport</th><th>Start local</th><th>Status</th><th>Piete</th><th>Case</th></tr></thead><tbody>' + rows + '</tbody></table></div><div class="mobile-events">' + cards + '</div>';
  }

  function renderDashboard(query) {
    var sport = safeSport(query);
    var windowValue = safeWindow(query);
    var visibleEvents = filteredEvents(sport, windowValue);
    var marketCount = EVENTS.reduce(function (sum, event) { return sum + event.markets.length; }, 0);
    var opportunityCount = calculateOpportunities(0.02).length;
    var latency = INITIAL_RENDER_LATENCY_MS;
    return pageHead("Observator offline", "Dashboard Market Lens", "O vedere locala, determinista si complet offline asupra unor date sportive demonstrative generate relativ la lansarea aplicatiei.") +
      warningNotice() +
      '<section class="section grid metric-grid" aria-label="Metrici principale">' +
      '<article class="panel metric-card metric-cyan"><span class="metric-label">Evenimente</span><strong class="metric-value">' + EVENTS.length + '</strong><span class="metric-note">4 sporturi in setul local</span></article>' +
      '<article class="panel metric-card metric-violet"><span class="metric-label">Piete configurate</span><strong class="metric-value">' + marketCount + '</strong><span class="metric-note">Conform providerului mock</span></article>' +
      '<article class="panel metric-card metric-emerald"><span class="metric-label">Case sintetice</span><strong class="metric-value">' + BOOKMAKERS.length + '</strong><span class="metric-note">Exact 5 surse fictive</span></article>' +
      '<article class="panel metric-card metric-amber"><span class="metric-label">Acoperire declarata</span><strong class="metric-value">100%</strong><span class="metric-note">Doar pentru setul mock</span></article>' +
      '<article class="panel metric-card metric-rose"><span class="metric-label">Oportunitati edge ≥ 2 pp</span><strong class="metric-value">' + opportunityCount + '</strong><span class="metric-note">Calculate local, nu garantate</span></article></section>' +
      '<section class="section grid status-grid" aria-label="Stare provider local">' +
      '<article class="panel status-item"><div class="status-copy"><strong>Status mock local</strong><span>Motor static fara retea</span></div><span class="status-badge status-good">Operational</span></article>' +
      '<article class="panel status-item"><div class="status-copy"><strong>Latenta locala</strong><span>Timp de randare initial</span></div><span class="status-badge status-good">' + latency + ' ms</span></article>' +
      '<article class="panel status-item"><div class="status-copy"><strong>Prospetime</strong><span>Generat la ' + escapeHtml(formatTime(APP_STARTED_AT)) + '</span></div><span class="status-badge status-waiting">' + escapeHtml(freshnessLabel()) + '</span></article></section>' +
      '<section class="section">' + filtersMarkup("/", sport, windowValue) + '</section>' +
      '<section class="section"><div class="section-head"><div><h2>Evenimente apropiate</h2><p>' + visibleEvents.length + ' rezultate pentru filtrul curent</p></div><a class="tag tag-cyan" href="#/events">Vezi toate</a></div>' + eventsTable(visibleEvents) + '</section>';
  }

  function renderEvents(query) {
    var sport = safeSport(query);
    var windowValue = safeWindow(query);
    var visibleEvents = filteredEvents(sport, windowValue);
    return pageHead("Calendar sintetic", "Evenimente", "Patru evenimente fictive, programate relativ la momentul lansarii. Orele sunt afisate in fusul local al sistemului.") +
      warningNotice() + '<section class="section">' + filtersMarkup("/events", sport, windowValue) + '</section>' +
      '<section class="section"><div class="section-head"><div><h2>Lista evenimentelor</h2><p>' + visibleEvents.length + ' din ' + EVENTS.length + ' evenimente sintetice</p></div></div>' + eventsTable(visibleEvents) + '</section>';
  }

  function marketTable(event, marketItem) {
    var headerSelections = marketItem.selections.map(function (selection) { return '<th>' + escapeHtml(selection) + '</th>'; }).join("");
    var rows = BOOKMAKERS.map(function (bookmaker) {
      var cells = marketItem.selections.map(function (_, selectionIndex) {
        return '<td><span class="odds-chip">' + decimal(quoteFor(event, marketItem, bookmaker, selectionIndex)) + '</span></td>';
      }).join("");
      return '<tr><td>' + escapeHtml(bookmaker.name) + '<span class="cell-subtitle">Sursa sintetica</span></td>' + cells + '</tr>';
    }).join("");
    var lineText = marketItem.line === null ? "fara linie" : "linie " + marketItem.line;
    var rules = marketItem.rules.length ? ' · ' + marketItem.rules.map(escapeHtml).join(" · ") : "";
    return '<article class="panel market-card"><header class="market-card-head"><div><h3>' + escapeHtml(MARKET_LABELS[marketItem.type] || marketItem.type) + '</h3><p>' + escapeHtml(marketItem.period + " · " + marketItem.scope + " · " + lineText) + rules + '</p></div><span class="tag ' + (marketItem.mutuallyExclusive ? "tag-emerald" : "tag-amber") + '">' + (marketItem.mutuallyExclusive ? "No-vig eligibil" : "Selectii suprapuse") + '</span></header>' +
      '<div class="table-shell"><table class="data-table odds-table"><thead><tr><th>Casa sintetica</th>' + headerSelections + '</tr></thead><tbody>' + rows + '</tbody></table></div></article>';
  }

  function renderEventDetail(eventId) {
    var event = EVENTS.filter(function (item) { return item.id === eventId; })[0];
    if (!event) return renderNotFound();
    return '<a class="breadcrumb" href="#/events">← Inapoi la evenimente</a>' +
      '<section class="panel detail-hero"><div class="detail-top"><div><span class="eyebrow">' + escapeHtml(event.competition) + '</span><h1 class="matchup">' + escapeHtml(event.home + " vs " + event.away) + '</h1><p class="page-description">Eveniment demonstrativ generat local. Start: ' + escapeHtml(formatDate(event.startsAt)) + '.</p><div class="detail-meta"><span class="tag tag-cyan">' + escapeHtml(SPORT_LABELS[event.sport]) + '</span><span class="tag">' + escapeHtml(event.country) + '</span><span class="tag tag-emerald">Programat</span><span class="tag tag-amber">Date sintetice</span></div></div><span class="source-stamp">Provider mock local</span></div></section>' +
      '<section class="section">' + warningNotice() + '</section>' +
      '<section class="section"><div class="section-head"><div><h2>Piete si cote deterministe</h2><p>' + event.markets.length + ' tipuri de piata · ' + BOOKMAKERS.length + ' case sintetice · perioada, scope-ul si linia sunt explicite</p></div></div><div class="market-list">' + event.markets.map(function (marketItem) { return marketTable(event, marketItem); }).join("") + '</div></section>';
  }

  function renderCoverage() {
    var allTypes = [];
    EVENTS.forEach(function (event) {
      event.markets.forEach(function (marketItem) {
        if (allTypes.indexOf(marketItem.type) === -1) allTypes.push(marketItem.type);
      });
    });
    var competitionRows = EVENTS.map(function (event) {
      return '<li><span>' + escapeHtml(SPORT_LABELS[event.sport]) + '</span><strong>' + escapeHtml(event.competition) + '</strong></li>';
    }).join("");
    var bookmakerRows = BOOKMAKERS.map(function (bookmaker) {
      return '<li><span>Casa fictiva</span><strong>' + escapeHtml(bookmaker.name) + '</strong></li>';
    }).join("");
    return pageHead("Contract provider", "Acoperire provider", "Inventarul exact al datelor pe care demonstratia locala le poate genera si limitele explicite ale providerului mock.") +
      warningNotice() +
      '<section class="section grid coverage-grid"><article class="panel coverage-card"><h2>Acoperire sintetica declarata</h2><div class="section-head"><p>Set mock disponibil local</p><strong class="numeric">100%</strong></div><div class="progress-track" role="progressbar" aria-label="Acoperire set mock" aria-valuemin="0" aria-valuemax="100" aria-valuenow="100"><span class="progress-value"></span></div><h3>Sporturi si competitii</h3><ul class="coverage-list">' + competitionRows + '</ul><h3>Tipuri de piata (' + allTypes.length + ' distincte)</h3><p>' + allTypes.map(function (type) { return '<span class="tag tag-cyan">' + escapeHtml(MARKET_LABELS[type] || type) + '</span>'; }).join(" ") + '</p></article>' +
      '<article class="panel coverage-card"><h2>Exact cinci case sintetice</h2><ul class="coverage-list">' + bookmakerRows + '</ul><h3>Perioade si settlement scope</h3><p><span class="tag">Meci complet</span> <span class="tag">Joc complet</span> <span class="tag">Timp regulamentar</span> <span class="tag">Prelungiri incluse</span> <span class="tag">Extra innings incluse</span></p></article></section>' +
      '<section class="section"><div class="section-head"><div><h2>Capabilitati si limitari</h2><p>Limitele nu sunt mascate prin date simulate suplimentare.</p></div></div><div class="grid capability-grid">' +
      '<article class="capability"><span class="capability-mark" aria-hidden="true">✓</span><div><strong>Date pre-match locale</strong><span>Evenimente si cote deterministe disponibile fara internet.</span></div></article>' +
      '<article class="capability"><span class="capability-mark" aria-hidden="true">✓</span><div><strong>Settlement explicit</strong><span>Perioada, scope-ul, linia si reguli relevante per piata.</span></div></article>' +
      '<article class="capability is-limited"><span class="capability-mark" aria-hidden="true">×</span><div><strong>Fara cote live sau istoric</strong><span>Nu exista refresh extern, feed live ori arhiva reala.</span></div></article>' +
      '<article class="capability is-limited"><span class="capability-mark" aria-hidden="true">×</span><div><strong>Fara player props</strong><span>Demonstratia acopera exclusiv pietele de eveniment enumerate.</span></div></article>' +
      '<article class="capability is-limited"><span class="capability-mark" aria-hidden="true">×</span><div><strong>Fara regiuni multiple</strong><span>Nicio disponibilitate comerciala in Romania sau alta regiune.</span></div></article>' +
      '<article class="capability is-limited"><span class="capability-mark" aria-hidden="true">×</span><div><strong>Fara case reale</strong><span>Numele, ofertele si cotele sunt complet fictive.</span></div></article></div></section>';
  }

  function renderOpportunities(query) {
    var threshold = safeThreshold(query);
    var opportunities = calculateOpportunities(threshold);
    var rows = opportunities.map(function (item) {
      return '<tr><td><a class="event-link" href="#/events/' + escapeHtml(item.event.id) + '">' + escapeHtml(item.event.home + " vs " + item.event.away) + '</a><span class="cell-subtitle">' + escapeHtml(item.event.competition) + '</span></td>' +
        '<td>' + escapeHtml(MARKET_LABELS[item.market.type] || item.market.type) + '<span class="cell-subtitle">' + escapeHtml(item.selection) + '</span></td>' +
        '<td>' + escapeHtml(item.bookmaker.name) + '</td><td class="numeric">' + decimal(item.odds) + '</td><td class="numeric">' + (item.consensus * 100).toFixed(2) + '%</td><td class="numeric">' + decimal(item.fairOdds) + '</td><td class="edge-positive">+' + (item.expectedValue * 100).toFixed(2) + '%</td><td class="edge-positive">+' + (item.edge * 100).toFixed(2) + ' pp</td></tr>';
    }).join("");
    var results = opportunities.length ?
      '<div class="table-shell"><table class="data-table"><thead><tr><th>Eveniment</th><th>Piata / selectie</th><th>Casa sintetica</th><th>Cota</th><th>Consens no-vig</th><th>Cota justa</th><th>EV estimat</th><th>Edge</th></tr></thead><tbody>' + rows + '</tbody></table></div>' :
      '<section class="panel state-panel"><span class="state-icon" aria-hidden="true">0</span><div><h2>Nicio oportunitate la pragul selectat</h2><p>Acesta este un rezultat legitim al calculului local. Reduceti pragul pentru a inspecta diferente mai mici; absenta rezultatelor nu este mascata.</p></div></section>';
    return pageHead("Analiza transparenta", "Oportunitati", "Diferente teoretice calculate exclusiv din cotele sintetice locale. Rezultatele nu sunt recomandari si nu implica profit real.") +
      warningNotice() +
      '<section class="section panel formula"><code>p_no-vig = (1 / cota) / suma(1 / cote) · consens = media celorlalte 4 case · EV = cota oferita × consens - 1 · edge = consens - 1 / cota oferita</code><p>Fiecare casa este exclusa din propriul consens (leave-one-out). Pietele cu selectii suprapuse, precum double chance, sunt excluse. Nu sunt aplicate mize, comisioane, lichiditate sau garantii.</p></section>' +
      '<section class="section"><div class="section-head"><div><h2>Rezultate calculate</h2><p>' + opportunities.length + ' rezultate la pragul curent</p></div><div class="threshold-control"><label for="threshold">Prag edge (pp)</label><select class="select-control" id="threshold" data-threshold><option value="0"' + (threshold === 0 ? " selected" : "") + '>0 pp</option><option value="0.02"' + (threshold === 0.02 ? " selected" : "") + '>2 pp</option><option value="0.05"' + (threshold === 0.05 ? " selected" : "") + '>5 pp</option></select></div></div>' + results + '</section>';
  }

  function renderNotFound() {
    return pageHead("Ruta necunoscuta", "Pagina nu a fost gasita", "Ruta solicitata nu exista in aceasta aplicatie offline.") +
      '<section class="panel state-panel"><span class="state-icon" aria-hidden="true">?</span><div><h2>Reveniti la Dashboard</h2><p><a class="event-link" href="#/">Deschide pagina principala</a></p></div></section>';
  }

  function setActiveNavigation(section) {
    Array.prototype.forEach.call(document.querySelectorAll("[data-nav]"), function (link) {
      var active = link.getAttribute("data-nav") === section;
      link.classList.toggle("nav-link-active", active);
      if (active) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    });
  }

  function focusedControlDescriptor() {
    var activeElement = document.activeElement;
    if (!activeElement || !app.contains(activeElement)) return null;
    if (activeElement.hasAttribute("data-threshold")) {
      return { type: "threshold" };
    }
    if (activeElement.hasAttribute("data-filter-key")) {
      return {
        type: "filter",
        key: activeElement.getAttribute("data-filter-key"),
        value: activeElement.getAttribute("data-filter-value")
      };
    }
    return null;
  }

  function restoreControlFocus(descriptor) {
    if (!descriptor) return false;
    if (descriptor.type === "threshold") {
      var thresholdControl = app.querySelector("[data-threshold]");
      if (!thresholdControl) return false;
      thresholdControl.focus();
      return true;
    }
    if (descriptor.type === "filter") {
      var controls = app.querySelectorAll("[data-filter-key]");
      for (var index = 0; index < controls.length; index += 1) {
        if (controls[index].getAttribute("data-filter-key") === descriptor.key && controls[index].getAttribute("data-filter-value") === descriptor.value) {
          controls[index].focus();
          return true;
        }
      }
    }
    return false;
  }

  function render() {
    var isInitialRender = !hasRenderedOnce;
    var focusDescriptor = focusedControlDescriptor();
    if (isInitialRender && typeof performance !== "undefined") {
      INITIAL_RENDER_LATENCY_MS = Math.max(1, Math.round(performance.now() - APP_BOOT_PERF));
    }
    var locationState = parseHash();
    var path = locationState.path;
    var section = "dashboard";
    var title = "Dashboard";
    var markup;
    if (path === "/") {
      markup = renderDashboard(locationState.query);
    } else if (path === "/events") {
      section = "events";
      title = "Evenimente";
      markup = renderEvents(locationState.query);
    } else if (path.indexOf("/events/") === 0) {
      section = "events";
      title = "Detaliu eveniment";
      var encodedId = path.slice("/events/".length);
      var eventId;
      try { eventId = decodeURIComponent(encodedId); } catch (error) { eventId = ""; }
      markup = renderEventDetail(eventId);
    } else if (path === "/provider-coverage") {
      section = "coverage";
      title = "Acoperire provider";
      markup = renderCoverage();
    } else if (path === "/opportunities") {
      section = "opportunities";
      title = "Oportunitati";
      markup = renderOpportunities(locationState.query);
    } else {
      section = "";
      title = "Pagina negasita";
      markup = renderNotFound();
    }
    app.innerHTML = markup;
    setActiveNavigation(section);
    document.title = title + " | Market Lens";
    if (!isInitialRender) {
      if (path === lastRenderedPath) {
        restoreControlFocus(focusDescriptor);
      }
      else {
        document.getElementById("main-content").focus();
      }
    }
    lastRenderedPath = path;
    hasRenderedOnce = true;
  }

  app.addEventListener("click", function (event) {
    var button = event.target.closest("[data-filter-key]");
    if (!button) return;
    var locationState = parseHash();
    var params = new URLSearchParams(locationState.query.toString());
    var key = button.getAttribute("data-filter-key");
    var value = button.getAttribute("data-filter-value");
    var path = button.getAttribute("data-filter-path") || locationState.path;
    if ((key === "sport" && Object.prototype.hasOwnProperty.call(SPORT_LABELS, value)) || (key === "window" && (value === "today" || value === "24h"))) {
      params.set(key, value);
      window.location.hash = "#" + path + "?" + params.toString();
    }
  });

  app.addEventListener("change", function (event) {
    if (!event.target.matches("[data-threshold]")) return;
    var value = event.target.value;
    if (value !== "0" && value !== "0.02" && value !== "0.05") return;
    var params = new URLSearchParams();
    params.set("threshold", value);
    window.location.hash = "#/opportunities?" + params.toString();
  });

  window.addEventListener("hashchange", render);
  if (!window.location.hash) window.location.replace("#/");
  else render();
}());
