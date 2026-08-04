const marketLabels: Record<string, string> = {
  h2h: "Câștigător",
  one_x_two: "1X2",
  draw_no_bet: "Egal fără pariu",
  double_chance: "Șansă dublă",
  totals: "Total goluri",
  total: "Total puncte",
  btts: "Ambele marchează",
  asian_handicap: "Handicap asiatic",
  game_spread: "Handicap game-uri",
  game_total: "Total game-uri",
  set_spread: "Handicap seturi",
  spread: "Handicap",
  run_line: "Run line",
};

const periodLabels: Record<string, string> = {
  full_match: "Meci complet",
  full_game: "Partidă completă",
};

const scopeLabels: Record<string, string> = {
  regulation: "Timp regulamentar",
  overtime_included: "Prelungiri incluse",
  extra_innings_included: "Extra innings incluse",
};

const statusLabels: Record<string, string> = {
  healthy: "Operațional",
  ok: "Operațional",
  not_collected: "Nelectat încă",
  degraded: "Degradat",
  failed: "Eroare",
  upcoming: "Programat",
};

const featureLabels: Record<string, string> = {
  live_odds: "Cote live",
  historical_odds: "Istoric cote",
  player_props: "Piețe pe jucători",
  multi_region: "Regiuni multiple",
  real_bookmaker_availability: "Disponibilitate case reale",
  supports_live: "Cote live",
  supports_historical: "Date istorice",
  supports_player_props: "Piețe pe jucători",
  supports_multiple_regions: "Regiuni multiple",
};

export function marketLabel(value: string): string {
  return marketLabels[value] ?? value.replace(/_/g, " ");
}

export function periodLabel(value: string): string {
  return periodLabels[value] ?? value.replace(/_/g, " ");
}

export function scopeLabel(value: string): string {
  return scopeLabels[value] ?? value.replace(/_/g, " ");
}

export function statusLabel(value: string): string {
  return statusLabels[value] ?? value.replace(/_/g, " ");
}

export function featureLabel(value: string): string {
  return featureLabels[value] ?? value.replace(/_/g, " ");
}
