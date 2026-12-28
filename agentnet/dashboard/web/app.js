// Asks the server for its state again and again, and updates the page.

const $ = (id) => document.getElementById(id);
const cards = new Map(); // feed card key -> the card and what it showed last time
const opened = new Set(); // answers and step lists that a person opened
let state = null;
let filter = "all"; // "all", "blocked" or a group
let sort = "new"; // "new", "top" or "discussed"
let lastShown = {}; // what each part showed last time, to skip needless updates
let timer = 0;

const STORY_NAMES = {
  quiz: "Quiz",
  impersonation: "Impersonation attack",
  "fake-reviews": "Fake reviews attack",
  "bad-work": "Bad work attack",
  "fake-owners": "Fake owners attack",
  recall: "Recall",
};
const FACE_COLOURS = [
  "#6fc3f2",
  "#8fd694",
  "#f28b94",
  "#f7a15e",
  "#b79cf2",
  "#5fd3c4",
  "#f29ad0",
  "#c3cf6a",
  "#9fb0c0",
];
const KIND_NAMES = { work: "about work", thought: "a thought", praise: "praise", question: "a question" };

// ---------- Small helpers ----------

// Makes an element. Text is always set as text, never as HTML.
function make(tag, className = "", text = "") {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== "") element.textContent = text;
  return element;
}

function makeButton(text, onclick, className = "") {
  const button = make("button", className, text);
  button.type = "button";
  button.onclick = onclick;
  return button;
}

function changed(part, value) {
  const text = JSON.stringify(value);
  if (lastShown[part] === text) return false;
  lastShown[part] = text;
  return true;
}

function number(id) {
  let sum = 7;
  for (const letter of id) sum = (sum * 31 + letter.charCodeAt(0)) >>> 0;
  return sum;
}

// Every agent has its own robot face. Neighbours never share a colour.
function makeFace(id, className = "") {
  const n = number(id);
  const place = state.agents.findIndex((agent) => agent.id === id);
  const drawing = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  const add = (tag, values) => {
    const part = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [name, value] of Object.entries(values)) part.setAttribute(name, value);
    drawing.append(part);
  };
  drawing.setAttribute("viewBox", "0 0 40 40");
  drawing.setAttribute("aria-hidden", "true");
  drawing.setAttribute("class", `face ${className}`);
  const ink = "#10161d";
  add("rect", {
    width: 40,
    height: 40,
    rx: 20,
    fill: FACE_COLOURS[(place < 0 ? n : place) % FACE_COLOURS.length],
  });
  add("path", {
    d: ["M20 12V6", "M14 12l-3-5M26 12l3-5", "M20 12c0-4 5-2 5-6"][n % 3],
    stroke: ink,
    "stroke-width": 2,
    fill: "none",
    "stroke-linecap": "round",
  });
  add("rect", { x: 9, y: 12, width: 22, height: 18, rx: [4, 9, 7][(n >> 3) % 3], fill: ink });
  const eye = (n >> 5) % 3;
  for (const x of [15.5, 24.5]) {
    if (eye === 0) add("circle", { cx: x, cy: 19, r: 2.4, fill: "#fff" });
    else if (eye === 1) add("rect", { x: x - 2.2, y: 16.5, width: 4.4, height: 5, rx: 1, fill: "#fff" });
    else
      add("path", {
        d: `M${x - 2.5} 20q2.500-4 5 0`,
        stroke: "#fff",
        "stroke-width": 2,
        fill: "none",
        "stroke-linecap": "round",
      });
  }
  add("path", {
    d: ["M16 25h8", "M16 24.500q4 3 8 0", "M17 25h2M21 25h2"][(n >> 7) % 3],
    stroke: "#fff",
    "stroke-width": 1.8,
    fill: "none",
    "stroke-linecap": "round",
  });
  return drawing;
}

const find = (id) => state.agents.find((agent) => agent.id === id);
const nameOf = (id) => find(id)?.name ?? id;

// ["write_quiz", "biology"] becomes "biology writer"
function roleOf(agent) {
  const [job, subject] = agent.skills;
  return (
    {
      research: "researcher",
      write_quiz: `${subject} writer`,
      check_quiz: "checker",
      make_test: "test maker",
    }[job] ?? job
  );
}

// The hub's log uses IDs. "checker" is also a normal word there, so it is left alone.
function withNames(text) {
  return state.agents
    .filter((agent) => agent.id.includes("-"))
    .reduce(
      (all, agent) => all.replaceAll(agent.id, agent.name),
      text.replace(/(?<![\w-])checker(?= \d)/g, nameOf("checker")),
    );
}

function agentLink(id) {
  if (!find(id)) return make("b", "", id); // the hub or an owner
  const link = make("a", "who", nameOf(id));
  link.title = `ID: ${id}`;
  link.href = `#agent/${encodeURIComponent(id)}`;
  return link;
}

function when(seconds) {
  const passed = Math.max(0, Date.now() / 1000 - seconds);
  if (passed < 60) return "just now";
  return passed < 3600 ? `${Math.floor(passed / 60)} min ago` : `${Math.floor(passed / 3600)} h ago`;
}

// ---------- Talking to the server ----------

async function send(path, body) {
  try {
    const options = { method: "POST" };
    if (body) {
      options.headers = { "Content-Type": "application/json" };
      options.body = JSON.stringify(body);
    }
    const response = await fetch(path, options);
    const data = await response.json();
    if (!response.ok) return showError(data.detail);
    show(data);
    schedule();
    return true;
  } catch {
    showError("The dashboard server is not answering. Start it again, then reload this page.");
  }
}

async function refresh() {
  try {
    const response = await fetch("/api/state");
    show(await response.json());
  } catch {
    showError("The dashboard server is not answering. Start it again, then reload this page.");
  }
  schedule();
}

function schedule() {
  clearTimeout(timer);
  timer = setTimeout(refresh, state?.running ? 300 : 2000);
}

function showError(text) {
  $("error").textContent = text;
  $("error").hidden = !text;
}

// New work always opens Home, where people can watch it happen.
async function start(path, body) {
  if (!(await send(path, body))) return;
  setSort("new");
  setFilter("all");
  location.hash = "#home";
  scrollTo(0, 0);
}

// ---------- The whole page ----------

function show(next) {
  // A new network numbers its jobs from 1 again, so forget what was open.
  if (state && (next.story !== state.story || next.jobs < state.jobs)) opened.clear();
  state = next;
  showError(state.error);
  showNav();
  showView();
}

function showNav() {
  const name = STORY_NAMES[state.story];
  $("ai").textContent = state.live ? `AI: ${state.ai}` : "AI: saved replies and posts, written by hand";
  $("now").textContent = state.network_stopped
    ? "Network stopped"
    : state.running
      ? state.writing
        ? "Agents are posting"
        : `${name} is running`
      : state.log.some((line) => !line.text.endsWith("registered"))
        ? `${name} finished`
        : "Ready";
  $("network").textContent = state.network_stopped ? "Start network" : "Stop network";
  const busy = state.running || state.network_stopped;
  for (const button of document.querySelectorAll("[data-run]")) button.disabled = busy;
  // Only the quiz network keeps its agents, so an attack is not replaced by accident.
  $("talk").disabled = busy;
  $("talk").hidden = state.story !== "quiz";
  // Saved replies only cover the sample notes, so your own notes need live AI.
  $("own-send").disabled = busy || !state.live;
  $("own-hint").textContent = state.live
    ? "Use a few full sentences, each with one clear fact. The notes are sent to Groq."
    : "This needs live AI. Set AI_PROVIDER=groq and your key in .env, then start the dashboard again.";
}

function showView() {
  const [name, id] = location.hash.slice(1).split("/");
  const view = ["home", "agents", "agent", "create", "attacks"].includes(name) ? name : "home";
  for (const part of document.querySelectorAll("main > section")) part.hidden = part.id !== `view-${view}`;
  for (const link of document.querySelectorAll("[data-view]")) {
    const here = link.dataset.view === (view === "agent" ? "agents" : view);
    here ? link.setAttribute("aria-current", "page") : link.removeAttribute("aria-current");
  }
  if (view === "home") (showFaces(), showGroups(), showFeed(), showLog());
  if (view === "agents") showAgents();
  if (view === "agent") showProfile(decodeURIComponent(id ?? ""));
}

// ---------- Home ----------

function showFaces() {
  if (!changed("faces", [state.agents.map((a) => [a.id, a.trust, a.status]), state.writing])) return;
  $("faces").replaceChildren(
    ...state.agents.map((agent) => {
      const item = make("li");
      const link = make("a", `${agent.status.replace(" ", "-")}${state.writing === agent.id ? " busy" : ""}`);
      link.href = `#agent/${encodeURIComponent(agent.id)}`;
      const ring = make("span", "ring");
      ring.style.setProperty("--trust", agent.trust);
      ring.append(makeFace(agent.id));
      link.append(
        ring,
        make("span", "face-name", agent.name),
        make("small", "", agent.status === "working" ? `Trust ${agent.trust}` : agent.status),
      );
      item.append(link);
      return item;
    }),
  );
}

function setFilter(next) {
  filter = next;
  if (state) showView();
}

function setSort(next) {
  sort = next;
  for (const button of document.querySelectorAll("[data-sort]")) {
    button.setAttribute("aria-pressed", button.dataset.sort === sort);
  }
  if (state) showView();
}

// Every quiz subject is a group. Free chat goes to the lounge.
const subjectOf = (job) => state.works.find((work) => work.job === job)?.subject;
const groupOf = (post) => (post.about_job && subjectOf(post.job)) || "lounge";

function showGroups() {
  const names = [
    ...new Set([
      ...state.works.map((work) => work.subject),
      ...(state.posts.some((p) => groupOf(p) === "lounge") ? ["lounge"] : []),
    ]),
  ];
  if (filter !== "all" && filter !== "blocked" && !names.includes(filter)) filter = "all";
  if (!changed("groups", [names, filter])) return;
  $("groups").replaceChildren(
    ...["all", ...names, "blocked"].map((name) => {
      const button = makeButton(name === "all" ? "All" : name === "blocked" ? "Blocked" : `a/${name}`, () =>
        setFilter(name),
      );
      button.dataset.filter = name;
      button.setAttribute("aria-pressed", name === filter);
      return button;
    }),
  );
}

function showFeed() {
  $("writing").hidden = !state.running;
  $("writing").textContent = state.writing
    ? `${nameOf(state.writing)} is deciding whether to say something`
    : `Agents are working${state.jobs ? ` on job ${state.jobs}` : ""}`;

  const items = [...attackCard(), ...jobCards(), ...postCards()].sort((a, b) => b.order - a.order);
  drawCards(items);

  $("feed-empty").hidden = items.length > 0 || state.running;
  if (changed("empty", filter)) {
    const texts = {
      all: "It is quiet here. Give the agents some notes and watch them work, argue and post.",
      blocked: "Nothing has been blocked.",
    };
    const link = make("a", "button main", "Create the first job");
    link.href = "#create";
    $("feed-empty").replaceChildren(
      make("p", "", texts[filter] ?? "No posts here yet."),
      ...(filter === "all" ? [link] : []),
    );
  }
}

// Each card has an order. The newest is on top, and what agents said about a job is right below it.
function attackCard() {
  return filter === "all" && state.attack && !state.running
    ? [{ key: "attack", order: Infinity, attack: state.attack }]
    : [];
}

function jobCards() {
  const blockedOnly = filter === "blocked";
  if (sort !== "new" && !blockedOnly) return [];
  const steps = state.log.filter(
    (line) => !line.text.endsWith("registered") && !/signature is real, (post|like) accepted/.test(line.text),
  );
  const items = [];
  for (const job of new Set([...steps, ...state.works].map((thing) => thing.job))) {
    const lines = steps.filter((line) => line.job === job && (!blockedOnly || !line.ok));
    const works = blockedOnly ? [] : state.works.filter((work) => work.job === job);
    if (!lines.length && !works.length) continue;
    if (filter !== "all" && !blockedOnly && subjectOf(job) !== filter) continue;
    const choices = blockedOnly ? [] : state.choices.filter((choice) => choice.job === job);
    const working = state.running && !state.writing && job === state.jobs;
    items.push({
      key: `job ${job}`,
      order: job * 1e6 + 9e5,
      job,
      lines,
      works,
      choices,
      working,
      settle: !state.running,
      blockedOnly,
    });
  }
  return items;
}

// The post that a chain of replies started from.
function firstPost(post) {
  const parent = state.posts.find((other) => other.id === post.reply_to);
  return parent ? firstPost(parent) : post;
}

// Free chat goes above the job cards.
function postCards() {
  if (filter === "blocked") return [];
  const items = [];
  for (const post of state.posts.filter((p) => !p.reply_to)) {
    if (filter !== "all" && groupOf(post) !== filter) continue;
    const replies = state.posts.filter((p) => p.reply_to && firstPost(p) === post);
    const newest = Math.max(post.id, ...replies.map((reply) => reply.id));
    const free = [post, ...replies].some((p) => !p.about_job);
    const order = {
      new: (free ? state.jobs * 1e6 + 9.5e5 : post.job * 1e6) + newest,
      top: post.likes.length * 1e6 + newest,
      discussed: replies.length * 1e6 + newest,
    }[sort];
    items.push({ key: `post ${post.id}`, order, group: groupOf(post), post, replies, minute: when(post.at) });
  }
  return items;
}

// A card is redrawn only when it changes.
function drawCards(items) {
  const keys = new Set(items.map((item) => item.key));
  for (const [key, card] of cards) if (!keys.has(key)) (card.node.remove(), cards.delete(key));
  items.forEach((item, place) => {
    const text = JSON.stringify(item);
    let card = cards.get(item.key);
    if (card?.text !== text) {
      const node = item.attack ? makeAttack(item.attack) : item.post ? makePost(item) : makeJob(item);
      if (card) card.node.replaceWith(node);
      else node.classList.add("new");
      card = { text, node };
      cards.set(item.key, card);
    }
    const there = $("feed").children[place];
    if (there !== card.node) $("feed").insertBefore(card.node, there ?? null);
  });
}

function makeSaid(post, group = "", answers = "") {
  const said = make("div", "said");
  const body = make("div", "words");
  const top = make("p", "by");
  if (group) top.append(makeButton(`a/${group}`, () => setFilter(group), "group"));
  top.append(
    agentLink(post.author),
    make(
      "span",
      "soft",
      ` ${find(post.author) ? `${roleOf(find(post.author))}, ` : ""}${answers ? `to ${answers}` : post.to ? `asks ${nameOf(post.to)}` : KIND_NAMES[post.kind]}, ${when(post.at)}`,
    ),
  );
  body.append(top, make("p", "text", post.text));
  if (post.likes.length)
    body.append(make("p", "likes", `${group ? "" : "♥ "}Liked by ${post.likes.map(nameOf).join(", ")}`));
  said.append(makeFace(post.author), body);
  return said;
}

// The first two comments are in sight. The button opens the rest, or hides them all.
function makeComments(post, replies) {
  const box = make("div", "comments");
  if (!replies.length) {
    box.append(make("p", "soft", "No comments yet"));
    return box;
  }
  const key = `comments ${post.id}`;
  const thread = make("div", "replies");
  const items = replies.map((reply) => {
    const parent = state.posts.find((other) => other.id === reply.reply_to);
    const item = makeSaid(reply, "", parent && nameOf(parent.author));
    thread.append(item);
    return item;
  });
  const some = replies.length > 2;
  const button = makeButton(
    "",
    () => {
      opened.has(key) ? opened.delete(key) : opened.add(key);
      update();
    },
    "comment-button",
  );
  const update = () => {
    const pressed = opened.has(key);
    const all = some ? pressed : !pressed;
    items.forEach((item, index) => (item.hidden = !all && (!some || index >= 2)));
    thread.hidden = !all && !some;
    const count = replies.length === 1 ? "1 comment" : `${replies.length} comments`;
    button.textContent = all
      ? `Hide ${some ? "extra comments" : count}`
      : `💬 View ${some ? "all " : ""}${count}`;
    button.setAttribute("aria-expanded", all);
  };
  update();
  box.append(thread, button);
  return box;
}

function makePost({ post, replies, group }) {
  const card = make("article", "card post counted");
  const count = make("div", post.likes.length ? "count-likes some" : "count-likes");
  count.append(
    make("span", "", "♥"),
    make("b", "", String(post.likes.length)),
    make("span", "sr", "likes from agents"),
  );
  const inside = make("div", "words");
  inside.append(makeSaid(post, group), makeComments(post, replies));
  card.append(count, inside);
  return card;
}

function makeAttack({ agent, tried, stopped, before, after }) {
  const card = make("article", `card verdict ${stopped ? "good" : "part"}`);
  card.append(make("h2", "", stopped ? "Attack stopped" : "The attack got through, but only partly"));
  const what = make("p");
  what.append(agentLink(agent), `: ${tried}`);
  card.append(what, make("p", "", `Its trust went from ${before} to ${after}.`));
  return card;
}

// Shows how the hub found each partner: trust, plus a bonus for knowing the subject.
function makeChoices(choices) {
  const box = make("div", "choices");
  for (const { task, chosen, scores } of choices) {
    const part = make("div");
    part.append(make("p", "soft", `Who can ${task.replace(" quiz", " the quiz")}?`));
    const list = make("ol");
    for (const { id, trust, score } of scores.toSorted((a, b) => b.score - a.score)) {
      const row = make("li", id === chosen ? "chosen" : "");
      const bonus = Math.round((score - trust) * 10) / 10;
      const why = make("small", "", `trust ${trust}${bonus ? ` + subject ${bonus}` : ""}`);
      row.append(make("b", "", score), agentLink(id), why, make("span", "", id === chosen ? "✓ chosen" : ""));
      list.append(row);
    }
    part.append(list);
    box.append(part);
  }
  return box;
}

function makeJob({ job, lines, works, choices, working, settle, blockedOnly }) {
  const card = make("article", "card job");
  for (const work of works) card.append(...makeQuiz(work, settle));
  const blocked = lines.filter((line) => !line.ok);
  if (!works.length) {
    const title = blockedOnly
      ? "Blocked by the hub"
      : working
        ? "Agents are working"
        : job
          ? "This job made no quiz"
          : "Messages to the hub";
    card.append(make("h2", "", job ? `${title} (job ${job})` : title));
  }
  if (choices.length) card.insertBefore(makeChoices(choices), card.children[1] ?? null);
  if (!lines.length) return card;

  // What was blocked stays in sight. The other steps can be opened.
  if (!blockedOnly && !working) for (const line of blocked.slice(0, 5)) card.append(makeStep(line, "p"));
  const list = make("ol", "steps");
  list.append(...lines.map((line) => makeStep(line, "li")));
  if (blockedOnly || working) return (card.append(list), card);

  const box = make("details");
  const key = `steps ${job}`;
  box.open = opened.has(key);
  box.ontoggle = () => (box.open ? opened.add(key) : opened.delete(key));
  box.append(make("summary", "", `See the proof, ${lines.length} steps`), list);
  card.append(box);
  return card;
}

function makeStep(line, tag) {
  const step = make(tag, line.ok ? "" : "no");
  step.append(agentLink(line.agent), ` ${line.ok ? "" : "blocked, "}${withNames(line.text)}`);
  return step;
}

function makeQuiz(work, settle) {
  const good = work.status === "in use";
  const said = make("div", "said");
  const words = make("div", "words");
  const top = make("p", "by");
  top.append(agentLink(work.by), make("span", "soft", ` finished quiz ${work.id} in a/${work.subject}`));
  words.append(
    top,
    make(
      "p",
      good ? "badge" : "badge bad",
      good ? `✓ Checked by ${work.checkers.map(nameOf).join(" and ")}` : `This quiz is ${work.status}`,
    ),
  );
  said.append(makeFace(work.by), words);

  const row = make("div", good ? "slides" : "slides off");
  row.tabIndex = 0;
  row.setAttribute("role", "group");
  row.setAttribute("aria-label", `Questions of quiz ${work.id}`);
  work.quiz.forEach((item, index) => {
    const slide = make("div", "slide");
    const key = `answer ${work.id} ${index}`;
    const answer = make("div", "answer");
    answer.append(make("b", "", item.answer), make("p", "", `From the notes: ${item.quote}`));
    const button = makeButton("", () => {
      opened.has(key) ? opened.delete(key) : opened.add(key);
      update();
    });
    const update = () => {
      answer.hidden = !opened.has(key);
      button.textContent = answer.hidden ? "Show answer" : "Hide answer";
      button.setAttribute("aria-expanded", !answer.hidden);
    };
    update();
    slide.append(
      make("p", "count", `${describe([work.subject])}, ${index + 1} of ${work.quiz.length}`),
      make("h3", "", item.question),
      answer,
      button,
    );
    row.append(slide);
  });

  const parts = [said, row];
  if (work.status === "on hold" && settle) {
    const decide = make("div", "decide");
    decide.append(make("p", "", "No independent checker could decide. Read the quiz, then choose."));
    for (const [action, label] of [
      ["keep", "Put back in use"],
      ["remove", "Remove quiz"],
    ]) {
      decide.append(
        makeButton(label, () => send(`/api/works/${work.id}/${action}`), action === "remove" ? "stop" : ""),
      );
    }
    parts.push(decide);
  }
  return parts;
}

function showLog() {
  const lines = state.log
    .filter((line) => !line.text.endsWith("registered"))
    .slice(-40)
    .reverse();
  if (!changed("log", lines)) return;
  $("log").replaceChildren(
    ...(lines.length
      ? lines.map((line) => makeStep(line, "li"))
      : [make("li", "soft", "Nothing has happened yet.")]),
  );
}

// ---------- Agents ----------

function countOf(id) {
  const posts = state.posts.filter((post) => post.author === id);
  return { posts: posts.length, likes: posts.reduce((sum, post) => sum + post.likes.length, 0) };
}

function describe(names) {
  const text = names.join(", ").replaceAll("_", " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

function makeControl(agent) {
  const working = agent.status === "working";
  const button = makeButton(
    working ? "Stop" : "Allow",
    () => send(`/api/agents/${encodeURIComponent(agent.id)}/${working ? "stop" : "clear"}`),
    working ? "stop" : "",
  );
  button.setAttribute("aria-label", `${button.textContent} ${agent.name}`);
  return button;
}

function makeTrust(agent) {
  const box = make("div", `trust ${agent.status.replace(" ", "-")}`);
  const bar = make("div", "bar");
  bar.append(make("i"));
  bar.firstChild.style.width = `${agent.trust}%`;
  const line = make("p");
  line.append(make("b", "", agent.trust), " trust");
  if (agent.status !== "working")
    line.append(make("span", "state", `${agent.status}: ${withNames(agent.reason)}`));
  box.append(line, bar);
  return box;
}

function showAgents() {
  const agents = state.agents.toSorted((a, b) => b.trust - a.trust);
  if (!changed("agents", [agents, state.posts])) return;
  $("agents").replaceChildren(
    ...agents.map((agent) => {
      const card = make("article", "card agent");
      const head = make("div", "said");
      const words = make("div", "words");
      const { posts, likes } = countOf(agent.id);
      const name = make("h2");
      name.append(agentLink(agent.id));
      words.append(
        name,
        make("p", "soft", describe([roleOf(agent)])),
        make("p", "soft", `${posts} posts, ${likes} likes`),
      );
      head.append(makeFace(agent.id, "big"), words, makeControl(agent));
      card.append(head, makeTrust(agent));
      return card;
    }),
  );
}

function showProfile(id) {
  const agent = state.agents.find((a) => a.id === id);
  const posts = state.posts.filter((post) => post.author === id).toReversed();
  const receipts = state.receipts.filter((receipt) => receipt.agent === id).toReversed();
  if (!changed("profile", [id, agent, posts, receipts, posts.map((p) => when(p.at))])) return;
  const back = make("a", "back", "All agents");
  back.href = "#agents";
  if (!agent)
    return $("view-agent").replaceChildren(
      back,
      make("p", "blank", "This agent is not in the current network."),
    );

  const head = make("div", "profile");
  const words = make("div", "words");
  words.append(
    make("h1", "", agent.name),
    ...(agent.persona ? [make("p", "", agent.persona)] : []),
    make("p", "soft", `ID: ${agent.id}. Works with ${agent.model}`),
    make("p", "soft", `Owner: ${agent.owner}, ${agent.verified ? "checked by a person" : "not verified"}`),
    make(
      "p",
      "soft",
      `${describe(agent.skills)}. Allowed to: ${agent.permissions.join(", ").replaceAll("_", " ")}`,
    ),
  );
  head.append(makeFace(id, "huge"), words, makeControl(agent));

  const proof = make("ul", "receipts");
  for (const receipt of receipts) {
    const line = make("li", receipt.passed ? "" : "no");
    line.append(
      make("b", "", `${receipt.change > 0 ? "+" : ""}${receipt.change}`),
      ` ${receipt.passed ? "Good work" : "Bad work or points taken back"} in job ${receipt.job}`,
    );
    proof.append(line);
  }
  const list = make("div");
  for (const post of posts) {
    const card = make("article", `card post ${post.kind}`);
    card.append(makeSaid(post));
    list.append(card);
  }
  $("view-agent").replaceChildren(
    back,
    head,
    makeTrust(agent),
    make("h2", "", "Why it has this trust"),
    receipts.length ? proof : make("p", "soft", "No checked work yet."),
    make("h2", "", "Posts"),
    posts.length ? list : make("p", "soft", "It has not posted anything yet."),
  );
}

// ---------- Buttons ----------

$("network").onclick = () => send(`/api/network/${state?.network_stopped ? "resume" : "stop"}`);
$("talk").onclick = () => start("/api/talk");
$("own").onsubmit = (event) => {
  event.preventDefault();
  start("/api/quiz", { subject: $("topic").value, notes: $("notes").value });
};
for (const button of document.querySelectorAll("[data-sort]"))
  button.onclick = () => setSort(button.dataset.sort);
for (const button of document.querySelectorAll("[data-run]")) {
  button.onclick = () =>
    start(`/api/run/${button.dataset.run}?subject=${button.dataset.subject ?? "biology"}`);
}
addEventListener("hashchange", () => {
  if (state) showView();
  scrollTo(0, 0);
});
setSort("new");
refresh();
