const DATA_ROOT = "../FIFA_datasets/laliga2023_34";
const files = {
  table: `${DATA_ROOT}/team_stats/Laliga_table_2023_24.csv`,
  xgTable: `${DATA_ROOT}/team_stats/Laliga_table_xg_2023_24.csv`,
  attack: `${DATA_ROOT}/team_stats/expected_goals_team.csv`,
  defense: `${DATA_ROOT}/team_stats/expected_goals_conceded_team.csv`,
  possession: `${DATA_ROOT}/team_stats/possession_percentage_team.csv`,
  touches: `${DATA_ROOT}/team_stats/touches_in_opp_box_team.csv`,
  matches: `${DATA_ROOT}/team_stats/Laliga_matches_23_24.csv`,
  stadiums: `${DATA_ROOT}/team_stats/la_liga_stadiums.csv`,
  playerXg: `${DATA_ROOT}/player_stats/player_expected_goals.csv`,
  playerXa: `${DATA_ROOT}/player_stats/player_expected_assists.csv`
};

const processedFiles = {
  teamIntelligence: "../data/processed/team_intelligence.csv",
  playerIntelligence: "../data/processed/player_intelligence.csv",
  matchIntelligence: "../data/processed/match_intelligence.csv",
  poissonPredictions: "../models/goal_model_holdout_predictions.csv",
  marketTeamSummary: "../data/processed/football_data_uk_team_summary.csv"
};

const state = {
  teams: [],
  players: [],
  matches: [],
  stadiums: [],
  teamIntelligence: [],
  playerIntelligence: [],
  poissonPredictions: [],
  marketTeamSummary: []
};

function parseCSV(text) {
  const rows = [];
  let row = [];
  let cell = "";
  let quoted = false;

  for (let i = 0; i < text.length; i += 1) {
    const char = text[i];
    const next = text[i + 1];
    if (char === '"' && quoted && next === '"') {
      cell += '"';
      i += 1;
    } else if (char === '"') {
      quoted = !quoted;
    } else if (char === "," && !quoted) {
      row.push(cell);
      cell = "";
    } else if ((char === "\n" || char === "\r") && !quoted) {
      if (cell || row.length) {
        row.push(cell);
        rows.push(row);
        row = [];
        cell = "";
      }
      if (char === "\r" && next === "\n") i += 1;
    } else {
      cell += char;
    }
  }
  if (cell || row.length) {
    row.push(cell);
    rows.push(row);
  }

  const headers = rows.shift();
  return rows.map((values) => Object.fromEntries(headers.map((header, index) => [header, values[index] ?? ""])));
}

async function loadCSV(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`Could not load ${path}`);
  return parseCSV(await response.text());
}

function num(value) {
  const parsed = Number.parseFloat(String(value).replace(/[^\d.-]/g, ""));
  return Number.isFinite(parsed) ? parsed : 0;
}

function option(select, value) {
  const element = document.createElement("option");
  element.value = value;
  element.textContent = value;
  select.appendChild(element);
}

function metricCard(label, value, note) {
  return `<article class="kpi-card"><span>${label}</span><strong>${value}</strong><p>${note}</p></article>`;
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#039;"
  })[char]);
}

function scale(value, min, max, start, end) {
  if (max === min) return (start + end) / 2;
  return start + ((value - min) / (max - min)) * (end - start);
}

function chartFrame(width = 900, height = 380) {
  return { width, height, left: 58, right: 24, top: 28, bottom: 54 };
}

function renderScatter(id, rows, options) {
  const frame = chartFrame();
  const xs = rows.map(options.x);
  const ys = rows.map(options.y);
  const minX = Math.min(...xs) - (options.xPad || 3);
  const maxX = Math.max(...xs) + (options.xPad || 3);
  const minY = Math.min(...ys) - (options.yPad || 3);
  const maxY = Math.max(...ys) + (options.yPad || 3);
  const x1 = frame.left;
  const x2 = frame.width - frame.right;
  const y1 = frame.height - frame.bottom;
  const y2 = frame.top;
  const grid = [0, 1, 2, 3, 4].map((i) => {
    const y = y1 - (i / 4) * (y1 - y2);
    return `<line class="grid-line" x1="${x1}" x2="${x2}" y1="${y}" y2="${y}"></line>`;
  }).join("");
  const points = rows.map((row) => {
    const x = scale(options.x(row), minX, maxX, x1, x2);
    const y = scale(options.y(row), minY, maxY, y1, y2);
    const selected = options.selected?.(row);
    const color = options.color ? options.color(row) : selected ? "#138a36" : "#9aabba";
    const radius = selected ? 8 : 5;
    const label = selected || options.labelAll ? `<text class="point-label" x="${x + 9}" y="${y - 8}">${escapeHtml(options.label(row))}</text>` : "";
    return `<circle cx="${x}" cy="${y}" r="${radius}" fill="${color}"><title>${escapeHtml(options.tooltip(row))}</title></circle>${label}`;
  }).join("");
  document.getElementById(id).innerHTML = `<svg viewBox="0 0 ${frame.width} ${frame.height}" role="img" aria-label="${escapeHtml(options.title)}">${grid}<line x1="${x1}" x2="${x2}" y1="${y1}" y2="${y1}" stroke="#b7c2d0"></line><line x1="${x1}" x2="${x1}" y1="${y1}" y2="${y2}" stroke="#b7c2d0"></line>${points}<text class="axis-label" x="${(x1 + x2) / 2}" y="${frame.height - 14}" text-anchor="middle">${escapeHtml(options.xLabel)}</text><text class="axis-label" transform="translate(16 ${(y1 + y2) / 2}) rotate(-90)" text-anchor="middle">${escapeHtml(options.yLabel)}</text></svg>`;
}

function renderGroupedBars(id, rows, series, options) {
  const frame = chartFrame(900, 380);
  const x1 = frame.left;
  const x2 = frame.width - frame.right;
  const y1 = frame.height - frame.bottom;
  const y2 = frame.top;
  const maxY = Math.max(...rows.flatMap((row) => series.map((item) => item.value(row)))) * 1.15;
  const groupWidth = (x2 - x1) / rows.length;
  const barWidth = Math.min(42, groupWidth / (series.length + 1));
  const bars = rows.map((row, rowIndex) => {
    const groupX = x1 + rowIndex * groupWidth + groupWidth / 2;
    const labels = `<text class="axis-label" x="${groupX}" y="${y1 + 22}" text-anchor="middle">${escapeHtml(options.label(row))}</text>`;
    const rects = series.map((item, itemIndex) => {
      const value = item.value(row);
      const h = scale(value, 0, maxY, 0, y1 - y2);
      const x = groupX - (series.length * barWidth) / 2 + itemIndex * barWidth;
      const y = y1 - h;
      return `<rect x="${x}" y="${y}" width="${barWidth - 4}" height="${h}" rx="4" fill="${item.color}"><title>${escapeHtml(item.name)}: ${value.toFixed(1)}</title></rect>`;
    }).join("");
    return rects + labels;
  }).join("");
  const legend = series.map((item, index) => `<rect x="${x1 + index * 118}" y="8" width="12" height="12" fill="${item.color}"></rect><text class="axis-label" x="${x1 + 18 + index * 118}" y="19">${escapeHtml(item.name)}</text>`).join("");
  document.getElementById(id).innerHTML = `<svg viewBox="0 0 ${frame.width} ${frame.height}" role="img" aria-label="${escapeHtml(options.title)}">${legend}<line x1="${x1}" x2="${x2}" y1="${y1}" y2="${y1}" stroke="#b7c2d0"></line><line x1="${x1}" x2="${x1}" y1="${y1}" y2="${y2}" stroke="#b7c2d0"></line>${bars}</svg>`;
}

function renderLine(id, rows, options) {
  const frame = chartFrame(600, 280);
  const xs = rows.map((row) => row.x);
  const ys = rows.map((row) => row.y);
  const x1 = frame.left;
  const x2 = frame.width - frame.right;
  const y1 = frame.height - frame.bottom;
  const y2 = frame.top;
  const points = rows.map((row) => `${scale(row.x, Math.min(...xs), Math.max(...xs), x1, x2)},${scale(row.y, Math.min(...ys), Math.max(...ys), y1, y2)}`).join(" ");
  document.getElementById(id).innerHTML = `<svg viewBox="0 0 ${frame.width} ${frame.height}" role="img" aria-label="${escapeHtml(options.title)}"><line x1="${x1}" x2="${x2}" y1="${y1}" y2="${y1}" stroke="#b7c2d0"></line><line x1="${x1}" x2="${x1}" y1="${y1}" y2="${y2}" stroke="#b7c2d0"></line><polyline points="${points}" fill="none" stroke="#138a36" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"></polyline><text class="axis-label" x="${(x1 + x2) / 2}" y="${frame.height - 12}" text-anchor="middle">${escapeHtml(options.xLabel)}</text><text class="axis-label" transform="translate(14 ${(y1 + y2) / 2}) rotate(-90)" text-anchor="middle">${escapeHtml(options.yLabel)}</text></svg>`;
}

function buildTeams(raw) {
  const byName = new Map();
  raw.table.forEach((row) => {
    const [goalsFor, goalsAgainst] = row.scoresStr.split("-").map(num);
    byName.set(row.name, {
      team: row.name,
      rank: num(row.idx),
      played: num(row.played),
      wins: num(row.wins),
      draws: num(row.draws),
      losses: num(row.losses),
      goalsFor,
      goalsAgainst,
      goalDiff: num(row.goalConDiff),
      points: num(row.pts)
    });
  });

  raw.xgTable.forEach((row) => {
    const team = byName.get(row.name);
    if (!team) return;
    team.xg = num(row.xg);
    team.xga = num(row.xgConceded);
    team.xPoints = num(row.xPoints);
    team.xgDiff = num(row.xgDiff);
    team.pointsOver = team.points - team.xPoints;
    team.goalOver = team.goalsFor - team.xg;
    team.defensiveOver = team.xga - team.goalsAgainst;
  });

  raw.possession.forEach((row) => {
    const team = byName.get(row.Team);
    if (team) team.possession = num(row["Possession (%)"]);
  });

  raw.touches.forEach((row) => {
    const team = byName.get(row.Team);
    if (team) team.touchesBox = num(row["Touches in Opposition Box"]);
  });

  raw.attack.forEach((row) => {
    const team = byName.get(row.Team);
    if (team) team.xgOfficial = num(row["Expected Goals"]);
  });

  raw.defense.forEach((row) => {
    const team = byName.get(row.Team);
    if (team) team.xgaOfficial = num(row["Expected Goals Conceded"]);
  });

  return [...byName.values()].sort((a, b) => a.rank - b.rank);
}

function buildPlayers(raw) {
  const byKey = new Map();
  raw.playerXg.forEach((row) => {
    byKey.set(`${row.Player}|${row.Team}`, {
      player: row.Player,
      team: row.Team,
      xg: num(row["Expected Goals (xG)"]),
      goals: num(row["Actual Goals"]),
      minutes: num(row.Minutes),
      matches: num(row.Matches),
      country: row.Country
    });
  });
  raw.playerXa.forEach((row) => {
    const key = `${row.Player}|${row.Team}`;
    const player = byKey.get(key) || { player: row.Player, team: row.Team, minutes: num(row.Minutes), matches: num(row.Matches), country: row.Country };
    player.xa = num(row["Expected Assists (xA)"]);
    player.assists = num(row["Actual Assists"]);
    byKey.set(key, player);
  });
  return [...byKey.values()].map((player) => ({
    ...player,
    goalOver: (player.goals || 0) - (player.xg || 0),
    assistOver: (player.assists || 0) - (player.xa || 0),
    xg90: player.minutes ? player.xg / player.minutes * 90 : 0,
    goals90: player.minutes ? player.goals / player.minutes * 90 : 0
  }));
}

function fillSelectors() {
  const names = state.teamIntelligence.length ? state.teamIntelligence.map((team) => team.team) : state.teams.map((team) => team.team);
  ["team-focus", "team-a", "team-b", "player-team", "home-team", "away-team"].forEach((id) => {
    const select = document.getElementById(id);
    select.innerHTML = "";
    if (id === "player-team") option(select, "All teams");
    names.forEach((name) => option(select, name));
  });
  document.getElementById("team-a").value = "Real Madrid";
  document.getElementById("team-b").value = "Barcelona";
  document.getElementById("team-focus").value = "Real Madrid";
  document.getElementById("home-team").value = "Real Madrid";
  document.getElementById("away-team").value = "Barcelona";
  const fixtureSelect = document.getElementById("poisson-fixture");
  fixtureSelect.innerHTML = "";
  state.poissonPredictions.forEach((row) => option(fixtureSelect, row.match_id));
  const madridBetis = state.poissonPredictions.find((row) => row.home_team === "Real Madrid")?.match_id;
  if (madridBetis) fixtureSelect.value = madridBetis;
  const marketSeason = document.getElementById("market-season");
  marketSeason.innerHTML = "";
  [...new Set(state.marketTeamSummary.map((row) => row.season))].forEach((season) => option(marketSeason, season));
  if ([...marketSeason.options].some((item) => item.value === "2023/24")) marketSeason.value = "2023/24";
}

function renderKpis() {
  const teams = state.teamIntelligence.length ? state.teamIntelligence : state.teams;
  const champion = teams[0];
  const topXg = [...teams].sort((a, b) => b.xg - a.xg)[0];
  const topPointsOver = [...teams].sort((a, b) => (b.points_minus_xpoints ?? b.pointsOver) - (a.points_minus_xpoints ?? a.pointsOver))[0];
  const bestDefense = [...teams].sort((a, b) => a.goals_against - b.goals_against)[0];
  document.getElementById("kpi-grid").innerHTML = [
    metricCard("Champion", champion.team, `${champion.points} points, ${champion.goal_difference ?? champion.goalDiff} goal difference`),
    metricCard("Highest xG", topXg.team, `${topXg.xg.toFixed(1)} expected goals`),
    metricCard("Points over xPoints", topPointsOver.team, `${(topPointsOver.points_minus_xpoints ?? topPointsOver.pointsOver).toFixed(1)} points vs expectation`),
    metricCard("Best defense", bestDefense.team, `${bestDefense.goals_against ?? bestDefense.goalsAgainst} goals conceded`)
  ].join("");
}

function renderSnapshot() {
  const teams = state.teamIntelligence.length ? state.teamIntelligence : state.teams;
  const team = teams.find((item) => item.team === document.getElementById("team-focus").value);
  document.getElementById("team-snapshot").innerHTML = [
    ["Points", team.points],
    ["xPoints", (team.xpoints ?? team.xPoints).toFixed(1)],
    ["Goals - xG", (team.goals_minus_xg ?? team.goalOver).toFixed(1)],
    ["xGA - GA", (team.xga_minus_goals_against ?? team.defensiveOver).toFixed(1)]
  ].map(([label, value]) => `<div class="mini-stat"><span>${label}</span><strong>${value}</strong></div>`).join("");
}

function renderTeamCharts() {
  const selected = [document.getElementById("team-a").value, document.getElementById("team-b").value];
  const teams = state.teamIntelligence.length ? state.teamIntelligence : state.teams;

  renderScatter("points-chart", teams, {
    title: "Actual points vs expected points",
    x: (team) => team.xpoints ?? team.xPoints,
    y: (team) => team.points,
    label: (team) => team.team,
    selected: (team) => selected.includes(team.team),
    tooltip: (team) => `${team.team}: ${team.points} pts, ${(team.xpoints ?? team.xPoints).toFixed(1)} xPts`,
    xLabel: "Expected points",
    yLabel: "Actual points"
  });

  const chosenTeams = selected.map((name) => teams.find((team) => team.team === name));
  renderGroupedBars("attack-chart", chosenTeams, [
    { name: "xG", color: "#138a36", value: (team) => team.xg },
    { name: "Goals", color: "#f2c94c", value: (team) => team.goals_for ?? team.goalsFor }
  ], { title: "Attacking output", label: (team) => team.team });

  renderGroupedBars("defense-chart", chosenTeams, [
    { name: "xGA", color: "#2f80ed", value: (team) => team.xga },
    { name: "GA", color: "#d94f45", value: (team) => team.goals_against ?? team.goalsAgainst }
  ], { title: "Defensive output", label: (team) => team.team });

  renderScatter("style-map", teams, {
    title: "Team style map",
    x: (team) => team.attacking_threat_index ?? 50,
    y: (team) => team.defensive_resistance_index ?? 50,
    label: (team) => team.team,
    selected: (team) => selected.includes(team.team),
    color: (team) => selected.includes(team.team) ? "#138a36" : "#9aabba",
    tooltip: (team) => `${team.team}: ${team.style_cluster || "Unclustered"}`,
    xLabel: "Attacking threat index",
    yLabel: "Defensive resistance index",
    xPad: 5,
    yPad: 5
  });

  renderOverperformanceTable(teams);
  renderTeamReport(chosenTeams[0]);
}

function renderOverperformanceTable(teams) {
  renderTable("overperformance-table", [...teams].sort((a, b) => b.points_minus_xpoints - a.points_minus_xpoints).slice(0, 10), [
    { label: "Team", key: "team" },
    { label: "Pts-xPts", key: "points_minus_xpoints", format: (value) => value.toFixed(1) },
    { label: "G-xG", key: "goals_minus_xg", format: (value) => value.toFixed(1) },
    { label: "Style", key: "style_cluster" }
  ]);
}

function renderTeamReport(team) {
  document.getElementById("team-report").innerHTML = `<h3>${escapeHtml(team.team)}</h3><span class="tag">${escapeHtml(team.style_cluster || "Team profile")}</span><div class="report-grid">${[
    ["Attack index", team.attacking_threat_index?.toFixed(1) ?? "n/a"],
    ["Defense index", team.defensive_resistance_index?.toFixed(1) ?? "n/a"],
    ["Home PPM", team.home_points_per_match?.toFixed(2) ?? "n/a"],
    ["Away PPM", team.away_points_per_match?.toFixed(2) ?? "n/a"],
    ["Points-xPoints", team.points_minus_xpoints?.toFixed(1) ?? "n/a"],
    ["Goals-xG", team.goals_minus_xg?.toFixed(1) ?? "n/a"]
  ].map(([label, value]) => `<div class="mini-stat"><span>${label}</span><strong>${value}</strong></div>`).join("")}</div>`;
}

function renderTable(id, rows, columns) {
  document.getElementById(id).innerHTML = `<table><thead><tr>${columns.map((column) => `<th>${column.label}</th>`).join("")}</tr></thead><tbody>${rows.map((row) => `<tr>${columns.map((column) => `<td>${column.format ? column.format(row[column.key], row) : row[column.key]}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
}

function renderPlayers() {
  const team = document.getElementById("player-team").value;
  const minMinutes = num(document.getElementById("min-minutes").value);
  const players = state.playerIntelligence.length ? state.playerIntelligence : state.players;
  const filtered = players.filter((player) => player.minutes >= minMinutes && (team === "All teams" || player.team === team));
  const top = [...filtered].sort((a, b) => b.xg - a.xg).slice(0, 28);

  renderScatter("player-xg-chart", top, {
    title: "Goal output vs expected goals",
    x: (player) => player.xg,
    y: (player) => player.goals,
    label: (player) => player.player,
    labelAll: true,
    color: (player) => (player.goals_minus_xg ?? player.goalOver) >= 0 ? "#138a36" : "#d94f45",
    tooltip: (player) => `${player.player}: ${player.goals} goals, ${player.xg.toFixed(1)} xG`,
    xLabel: "Expected goals",
    yLabel: "Actual goals",
    xPad: 1,
    yPad: 1
  });

  renderTable("finishers-table", [...filtered].sort((a, b) => (b.goals_minus_xg ?? b.goalOver) - (a.goals_minus_xg ?? a.goalOver)).slice(0, 10), [
    { label: "Player", key: "player" },
    { label: "Team", key: "team" },
    { label: "G-xG", key: "goals_minus_xg", format: (value) => value.toFixed(1) }
  ]);
  renderTable("creators-table", [...filtered].sort((a, b) => (b.xa || 0) - (a.xa || 0)).slice(0, 10), [
    { label: "Player", key: "player" },
    { label: "Team", key: "team" },
    { label: "xA", key: "xa", format: (value) => (value || 0).toFixed(1) }
  ]);
  renderTable("player-board", [...filtered].sort((a, b) => b.finishing_score - a.finishing_score).slice(0, 18), [
    { label: "Player", key: "player" },
    { label: "Team", key: "team" },
    { label: "Min", key: "minutes", format: (value) => Math.round(value) },
    { label: "Finishing", key: "finishing_score", format: (value) => value.toFixed(1) },
    { label: "Creation", key: "creator_score", format: (value) => value.toFixed(1) },
    { label: "Def Activity", key: "defensive_activity_score", format: (value) => value.toFixed(1) }
  ]);
}

function softmax(scores) {
  const exp = scores.map(Math.exp);
  const total = exp.reduce((sum, value) => sum + value, 0);
  return exp.map((value) => value / total);
}

function renderPredictor() {
  const teams = state.teamIntelligence.length ? state.teamIntelligence : state.teams;
  const selectedFixture = state.poissonPredictions.find((row) => row.match_id === document.getElementById("poisson-fixture").value);
  if (selectedFixture) {
    document.getElementById("home-team").value = selectedFixture.home_team;
    document.getElementById("away-team").value = selectedFixture.away_team;
  }
  const home = teams.find((team) => team.team === document.getElementById("home-team").value);
  const away = teams.find((team) => team.team === document.getElementById("away-team").value);
  let homeProb;
  let drawProb;
  let awayProb;
  if (selectedFixture) {
    homeProb = selectedFixture.poisson_home_win_prob;
    drawProb = selectedFixture.poisson_draw_prob;
    awayProb = selectedFixture.poisson_away_win_prob;
  } else {
    const strength = ((home.xg_difference ?? home.xgDiff) - (away.xg_difference ?? away.xgDiff)) / 25;
    const defense = ((home.xga_minus_goals_against ?? home.defensiveOver) - (away.xga_minus_goals_against ?? away.defensiveOver)) / 20;
    const points = (home.points - away.points) / 35;
    const homeAdvantage = 0.22;
    [homeProb, drawProb, awayProb] = softmax([strength + defense + points + homeAdvantage, -Math.abs(strength) * 0.45, -strength - defense - points]);
  }
  const rows = [
    [`${home.team} win`, homeProb],
    ["Draw", drawProb],
    [`${away.team} win`, awayProb]
  ];
  document.getElementById("probabilities").innerHTML = rows.map(([label, value]) => `<div class="prob-row"><div class="prob-label"><span>${label}</span><span>${Math.round(value * 100)}%</span></div><div class="prob-track"><div class="prob-fill" style="width:${value * 100}%"></div></div></div>`).join("");
  document.getElementById("goal-model-card").innerHTML = selectedFixture ? `<h3>${escapeHtml(selectedFixture.poisson_most_likely_score)}</h3><span class="tag">Most likely score</span><div class="report-grid">${[
    ["Home xG", selectedFixture.predicted_home_goals.toFixed(2)],
    ["Away xG", selectedFixture.predicted_away_goals.toFixed(2)],
    ["Over 2.5", `${Math.round(selectedFixture.poisson_over_2_5_prob * 100)}%`],
    ["BTTS", `${Math.round(selectedFixture.poisson_btts_prob * 100)}%`],
    ["Actual", selectedFixture.actual_score],
    ["Outcome", selectedFixture.actual_outcome]
  ].map(([label, value]) => `<div class="mini-stat"><span>${label}</span><strong>${value}</strong></div>`).join("")}</div>` : `<p>Select a holdout fixture to view Poisson scoreline probabilities.</p>`;
  document.getElementById("signal-list").innerHTML = [
    ["xG differential edge", ((home.xg_difference ?? home.xgDiff) - (away.xg_difference ?? away.xgDiff)).toFixed(1)],
    ["Points edge", (home.points - away.points).toFixed(0)],
    ["Defensive overperformance edge", ((home.xga_minus_goals_against ?? home.defensiveOver) - (away.xga_minus_goals_against ?? away.defensiveOver)).toFixed(1)],
    ["Home advantage prior", "+0.22"]
  ].map(([label, value]) => `<div class="signal"><span>${label}</span><strong>${value}</strong></div>`).join("");

  const byRound = new Map();
  state.matches.forEach((match) => {
    const round = num(match.Round);
    byRound.set(round, (byRound.get(round) || 0) + num(match.goal_total));
  });
  const rounds = [...byRound.keys()].sort((a, b) => a - b);
  renderLine("goals-trend", rounds.map((round) => ({ x: round, y: byRound.get(round) })), {
    title: "Goals by round",
    xLabel: "Round",
    yLabel: "Goals"
  });
}

function renderMap() {
  const lats = state.stadiums.map((row) => num(row.Latitude));
  const lngs = state.stadiums.map((row) => num(row.Longitude));
  const minLat = Math.min(...lats);
  const maxLat = Math.max(...lats);
  const minLng = Math.min(...lngs);
  const maxLng = Math.max(...lngs);
  const map = document.getElementById("stadium-map");
  map.innerHTML = "";
  state.stadiums.forEach((row) => {
    const x = 8 + ((num(row.Longitude) - minLng) / (maxLng - minLng)) * 84;
    const y = 92 - ((num(row.Latitude) - minLat) / (maxLat - minLat)) * 78;
    const marker = document.createElement("div");
    marker.className = "marker";
    marker.style.left = `${x}%`;
    marker.style.top = `${y}%`;
    marker.style.width = `${Math.max(10, Math.min(24, num(row.Capacity) / 3800))}px`;
    marker.style.height = marker.style.width;
    marker.title = `${row.Team} - ${row["Stadium Name"]} (${Number(num(row.Capacity)).toLocaleString()} capacity)`;
    marker.innerHTML = `<span>${row.Team}</span>`;
    map.appendChild(marker);
  });
}

function renderMarket() {
  const season = document.getElementById("market-season").value || "2023/24";
  const rows = state.marketTeamSummary.filter((row) => row.season === season);
  renderScatter("market-chart", rows, {
    title: "Points vs market expected points",
    x: (row) => row.market_expected_points,
    y: (row) => row.points,
    label: (row) => row.team,
    selected: (row) => Math.abs(row.points_minus_market_xpts) >= 8,
    tooltip: (row) => `${row.team}: ${row.points} pts, ${row.market_expected_points.toFixed(1)} market xPts`,
    xLabel: "Market expected points",
    yLabel: "Actual points",
    xPad: 3,
    yPad: 3
  });
  renderTable("market-over-table", [...rows].sort((a, b) => b.points_minus_market_xpts - a.points_minus_market_xpts).slice(0, 10), [
    { label: "Team", key: "team" },
    { label: "Pts", key: "points" },
    { label: "Market xPts", key: "market_expected_points", format: (value) => value.toFixed(1) },
    { label: "Edge", key: "points_minus_market_xpts", format: (value) => value.toFixed(1) }
  ]);
  renderTable("shot-volume-table", [...rows].sort((a, b) => b.shots_per_match - a.shots_per_match).slice(0, 10), [
    { label: "Team", key: "team" },
    { label: "Shots", key: "shots_per_match", format: (value) => value.toFixed(2) },
    { label: "SOT", key: "sot_per_match", format: (value) => value.toFixed(2) },
    { label: "Corners", key: "corners_per_match", format: (value) => value.toFixed(2) }
  ]);
}

function bindEvents() {
  ["team-focus"].forEach((id) => document.getElementById(id).addEventListener("change", renderSnapshot));
  ["team-a", "team-b"].forEach((id) => document.getElementById(id).addEventListener("change", renderTeamCharts));
  ["player-team", "min-minutes"].forEach((id) => document.getElementById(id).addEventListener("change", renderPlayers));
  ["home-team", "away-team", "poisson-fixture"].forEach((id) => document.getElementById(id).addEventListener("change", renderPredictor));
  document.getElementById("market-season").addEventListener("change", renderMarket);
}

async function init() {
  const raw = {};
  await Promise.all(Object.entries(files).map(async ([key, path]) => {
    raw[key] = await loadCSV(path);
  }));
  await Promise.all(Object.entries(processedFiles).map(async ([key, path]) => {
    try {
      raw[key] = await loadCSV(path);
    } catch {
      raw[key] = [];
    }
  }));

  state.teams = buildTeams(raw);
  state.players = buildPlayers(raw);
  state.matches = raw.matches;
  state.stadiums = raw.stadiums;
  state.teamIntelligence = (raw.teamIntelligence || []).map((row) => Object.fromEntries(Object.entries(row).map(([key, value]) => [key, Number.isFinite(Number(value)) && value.trim() !== "" ? Number(value) : value])));
  state.playerIntelligence = (raw.playerIntelligence || []).map((row) => Object.fromEntries(Object.entries(row).map(([key, value]) => [key, Number.isFinite(Number(value)) && value.trim() !== "" ? Number(value) : value])));
  state.poissonPredictions = (raw.poissonPredictions || []).map((row) => Object.fromEntries(Object.entries(row).map(([key, value]) => [key, Number.isFinite(Number(value)) && value.trim() !== "" ? Number(value) : value])));
  state.marketTeamSummary = (raw.marketTeamSummary || []).map((row) => Object.fromEntries(Object.entries(row).map(([key, value]) => [key, Number.isFinite(Number(value)) && value.trim() !== "" ? Number(value) : value])));

  fillSelectors();
  bindEvents();
  renderKpis();
  renderSnapshot();
  renderTeamCharts();
  renderPlayers();
  renderPredictor();
  renderMarket();
  renderMap();
}

init().catch((error) => {
  document.body.innerHTML = `<main><article class="panel"><h1>Dashboard failed to load</h1><p>${error.message}</p></article></main>`;
});
