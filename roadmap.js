"use strict";

const rows = [...document.querySelectorAll("article")];
// A step in a private repository has no link, so its status in the page stands.
const tracked = rows.filter(row => row.querySelector("a.number"));
const pilot = rows.filter(row => !row.hasAttribute("data-proposal"));
const count = document.querySelector("#count");
const meter = document.querySelector("#meter");
const sync = document.querySelector("#sync");
const snapshot = sync.textContent;
const expand = document.querySelector("#expand");
const theme = document.querySelector("#theme");
const disclosures = rows.map(row => row.querySelector("details"));
const systemTheme = matchMedia("(prefers-color-scheme: dark)");

function showTheme() {
  const choice = document.documentElement.dataset.theme;
  theme.setAttribute("aria-pressed", choice ? choice === "dark" : systemTheme.matches);
}

showTheme();
systemTheme.addEventListener("change", showTheme);
theme.addEventListener("click", () => {
  document.documentElement.dataset.theme = theme.getAttribute("aria-pressed") === "true" ? "light" : "dark";
  showTheme();
});
theme.hidden = false;

function updateExpand() {
  expand.textContent = disclosures.every(item => item.open) ? "Collapse all" : "Expand all";
}

for (const item of disclosures) item.addEventListener("toggle", updateExpand);
expand.addEventListener("click", () => {
  const open = !disclosures.every(item => item.open);
  for (const item of disclosures) item.open = open;
  updateExpand();
});
expand.hidden = false;

function openTarget() {
  const target = rows.find(row => "#" + row.id === location.hash);
  if (target) target.querySelector("details").open = true;
}

window.addEventListener("hashchange", openTarget);
openTarget();

function issueStatus(issue, row) {
  if (issue.state === "closed") {
    return issue.state_reason === "completed" ? row.dataset.done || "Completed" : "Closed";
  }
  if (issue.state !== "open" || !Array.isArray(issue.labels)) throw new Error("Missing issue state");
  const labels = issue.labels.map(label => label.name);
  if (labels.includes("blocked-on-data") || labels.includes("needs-owner")) return "On hold";
  if (labels.includes("in-progress")) return "In progress";
  if (labels.includes("approved")) return "Approved";
  return row.dataset.proposal === "" ? "Proposed" : "Planned";
}

function showProgress() {
  let done = 0;
  const bars = pilot.map(row => {
    const bar = document.createElement("i");
    if (row.dataset.state === "Completed") {
      bar.className = "done";
      done++;
    }
    return bar;
  });
  meter.replaceChildren(...bars);
  count.textContent = done + " of " + pilot.length + " pilot issues complete";
}

const search = new URL("https://api.github.com/search/issues");
const query = new URL(document.querySelector(".github").href).searchParams.get("q");
search.searchParams.set("q", "repo:AndrewGodlewsky/rising-repos-site " + query);
search.searchParams.set("per_page", "100");
const interval = 5 * 60 * 1000;
let lastAttempt = 0;
let lastSuccess = "";
let checking = false;

async function refresh() {
  if (document.hidden || checking || Date.now() - lastAttempt < interval) return;
  lastAttempt = Date.now();
  checking = true;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 12000);
  try {
    const response = await fetch(search, {
      credentials: "omit", cache: "no-store", signal: controller.signal
    });
    if (!response.ok) throw new Error("GitHub unavailable");
    const data = await response.json();
    if (data.incomplete_results) throw new Error("Incomplete search");

    // Keep one coherent snapshot if the search index temporarily omits a tracked issue.
    const states = tracked.map(row => {
      const issue = data.items.find(item => item.html_url === row.querySelector(".number").href);
      if (!issue) throw new Error("Missing issue");
      return issueStatus(issue, row);
    });
    tracked.forEach((row, index) => {
      row.dataset.state = states[index];
      row.querySelector(".status").textContent = states[index];
    });
    showProgress();
    lastSuccess = new Date().toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
    sync.textContent = "Checked GitHub at " + lastSuccess;
    sync.dataset.fresh = "";
  } catch {
    delete sync.dataset.fresh;
    sync.textContent = "Update unavailable · " + (lastSuccess ? "Last checked at " + lastSuccess : snapshot);
  } finally {
    clearTimeout(timeout);
    checking = false;
  }
}

showProgress();
refresh();
let timer = setInterval(refresh, interval);
document.addEventListener("visibilitychange", () => {
  clearInterval(timer);
  if (!document.hidden) {
    refresh();
    timer = setInterval(refresh, interval);
  }
});
