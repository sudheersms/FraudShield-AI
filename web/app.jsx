import React, { useState as state, useEffect as effect } from "react";
import { createRoot } from "react-dom/client";
import {
  ShieldCheck,
  Activity,
  LayoutDashboard,
  ArrowLeftRight,
  ShieldAlert,
  Globe2,
  FlaskConical,
  Download,
  Users,
  LogOut,
  ArrowUpRight,
  ChevronRight,
  Menu,
  X,
  ScanLine,
  Wallet,
  History,
  Send,
  FileText,
  Sparkles,
  Play,
  CircleCheck,
  Search,
  Clock3,
  ArrowRight,
  Database,
  LockKeyhole,
  MapPin,
} from "lucide-react";
import { geoNaturalEarth1, geoPath } from "d3-geo";
import { feature } from "topojson-client";
import world from "world-atlas/countries-110m.json";
import "./style.css";
const money = (n) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  }).format(n);
const time = (t) =>
  new Date(t).toLocaleString("en-IN", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
const colors = ["#43e2bb", "#ffbd69", "#ff708e", "#ab9bff"];
const statuses = ["approved", "review", "held", "declined"];
const proj = geoNaturalEarth1().scale(158).translate([455, 245]);
const land = geoPath(proj)(feature(world, world.objects.countries));
const cities = {
  Guntur: [80.44, 16.31],
  Hyderabad: [78.49, 17.38],
  Vijayawada: [80.65, 16.51],
  Dubai: [55.27, 25.2],
  London: [-0.12, 51.5],
  Singapore: [103.8, 1.35],
  Sydney: [151.2, -33.87],
  Tokyo: [139.7, 35.68],
  "New York": [-74, 40.71],
};
let key = sessionStorage.getItem("fs") || "";
async function api(url, body, download) {
  const res = await fetch(url, {
    method: body ? "POST" : "GET",
    headers: {
      "Content-Type": "application/json",
      Authorization: "Bearer " + key,
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    let j = await res.json().catch(() => ({}));
    if (res.status === 401 && key) {
      sessionStorage.removeItem("fs");
      location.reload();
    }
    throw Error(
      typeof j.detail === "string"
        ? j.detail
        : j.detail?.[0]?.msg || "Request failed",
    );
  }
  if (download) {
    let a = document.createElement("a");
    a.href = URL.createObjectURL(await res.blob());
    a.download = download;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    return;
  }
  return res.json();
}
const Brand = () => (
  <div className="brand">
    <ShieldCheck size={33} />
    FraudShield <em>AI</em>
  </div>
);
function Login({ enter }) {
  const [register, set] = state(false),
    [err, error] = state(""),
    [busy, wait] = state(false);
  async function login(body, signUp = false) {
    wait(true);
    error("");
    try {
      if (signUp) await api("/auth/register", body);
      let r = await api("/auth/login", body);
      key = r.token;
      sessionStorage.setItem("fs", key);
      enter(r.user);
    } catch (e) {
      error(e.message);
    } finally {
      wait(false);
    }
  }
  return (
    <main className="landing">
      <Brand />
      <div className="hero">
        <section>
          <div className="eyebrow">
            <span className="pulse" /> Financial security lab
          </div>
          <h1>
            Every payment
            <br />
            tells a <em>story.</em>
          </h1>
          <p>
            Explore simulated banking activity, investigate unusual payments and
            see how three machine learning models assess risk.
          </p>
          <div className="sample">
            <div className="row">
              <b>
                <Activity /> Transaction signals
              </b>
              <small>Demo preview</small>
            </div>
            <Chart
              data={[18, 25, 21, 34, 26, 38, 33, 42, 36, 51, 47, 59].map(
                (v, i) => ({
                  transactions: v,
                  flagged: Math.round(v / 6) + (i % 3),
                  date: String(i + 1),
                }),
              )}
              preview
            />
          </div>
        </section>
        <form
          className="panel login"
          onSubmit={(e) => {
            e.preventDefault();
            login(Object.fromEntries(new FormData(e.target)), register);
          }}
        >
          <h2>{register ? "Create demo account" : "Welcome back"}</h2>
          <p>
            {register
              ? "Start with a simulated balance of ₹2,50,000."
              : "Sign in to your secure workspace."}
          </p>
          {register && (
            <label>
              Full name
              <input required name="name" minLength={2} />
            </label>
          )}
          <label>
            Username
            <input name="username" required placeholder="Username" />
          </label>
          <label>
            Password
            <input
              required
              name="password"
              type="password"
              placeholder="Password"
              minLength={register ? 10 : 1}
            />
          </label>
          <button className="primary full" disabled={busy}>
            {register ? "Register" : "Sign in"}
            <ArrowRight />
          </button>
          <button
            type="button"
            className="plain full"
            onClick={() => set(!register)}
          >
            {register ? "Back to sign in" : "Create a customer account"}
          </button>
          {window.SHOW_DEMOS && (
            <>
              <div className="sep">Open a demo workspace</div>
              <div className="roles">
                {["Admin", "Analyst", "Customer"].map((r) => (
                  <button
                    key={r}
                    disabled={busy}
                    type="button"
                    onClick={() =>
                      login({
                        username: r.toLowerCase(),
                        password: r + "Demo@123",
                      })
                    }
                  >
                    {r}
                  </button>
                ))}
              </div>
            </>
          )}
          {err && <p className="error">{err}</p>}
        </form>
      </div>
      <small>Simulated payments only · No real money moves</small>
    </main>
  );
}
function Chart({ data, preview = false }) {
  const [focus, set] = state(null),
    max = Math.max(
      4,
      Math.ceil(Math.max(...data.map((d) => d.transactions), 1) / 4) * 4,
    );
  const x = (i) => 38 + (560 * i) / Math.max(1, data.length - 1),
    y = (n) => 192 - (165 * n) / max;
  return (
    <svg className="chart" viewBox="0 0 626 225" onMouseLeave={() => set(null)}>
      <defs>
        <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
          <stop stopColor="#43e2bb" stopOpacity=".3" />
          <stop offset="1" stopColor="#43e2bb" stopOpacity=".01" />
        </linearGradient>
      </defs>
      {[0, 1, 2, 3, 4].map((i) => (
        <g key={i}>
          <path
            d={"M38 " + y((i * max) / 4) + "h560"}
            stroke="#2a394a"
            strokeDasharray="4 5"
          />
          <text x={26} y={y((i * max) / 4) + 4} textAnchor="end">
            {(i * max) / 4}
          </text>
        </g>
      ))}
      {["transactions", "flagged"].map((k, j) => {
        let d = data
          .map((r, i) => (i ? "L" : "M") + x(i) + " " + y(r[k]))
          .join(" ");
        return (
          <g key={k}>
            {!j && <path d={d + " V192 H38 Z"} fill="url(#fill)" />}
            <path
              className="draw"
              d={d}
              fill="none"
              stroke={colors[j * 2]}
              strokeWidth="3"
              strokeLinejoin="round"
            />
            {data.map((r, i) => (
              <circle
                key={i}
                cx={x(i)}
                cy={y(r[k])}
                r={focus === i ? 6 : 4}
                fill={colors[j * 2]}
                stroke="#102032"
                strokeWidth="2"
              />
            ))}
          </g>
        );
      })}
      {data.map((r, i) => (
        <g key={i} onMouseEnter={() => set(i)} onClick={() => set(i)}>
          <rect x={x(i) - 25} width="50" height="205" fill="transparent" />
          <text x={x(i)} y="217" textAnchor="middle">
            {preview
              ? r.date
              : new Date(r.date + "T12:00:00Z").toLocaleDateString("en-GB", {
                  weekday: "short",
                  timeZone: "UTC",
                })}
          </text>
        </g>
      ))}
      {data[focus] && (
        <g
          transform={"translate(" + Math.min(x(focus), 420) + " 0)"}
          pointerEvents="none"
        >
          <rect width="190" height="26" rx="6" fill="#254058" />
          <text x="10" y="17" style={{ fill: "white" }}>
            {data[focus].transactions} payments · {data[focus].flagged} flagged
          </text>
        </g>
      )}
    </svg>
  );
}
function Ledger({ rows, open, title, more }) {
  return (
    <section className="panel">
      <div className="row">
        <h3>{title}</h3>
        {more && (
          <button className="plain" onClick={more}>
            View all <ArrowUpRight />
          </button>
        )}
      </div>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {[
                "Merchant",
                "Transaction ID",
                "Location",
                "Amount",
                "Risk / 100",
                "Status",
                "",
              ].map((t) => (
                <th key={t}>{t}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id} onClick={() => open(r)}>
                <td>
                  <b>{r.merchant}</b>
                  <small>{time(r.created_at)}</small>
                </td>
                <td>{r.id}</td>
                <td>{r.location}</td>
                <td>{money(r.amount)}</td>
                <td>
                  <span
                    className="risk"
                    style={{
                      color: colors[r.score >= 75 ? 2 : r.score >= 40 ? 1 : 0],
                    }}
                  >
                    <i>
                      <u style={{ width: r.score + "%" }} />
                    </i>
                    {r.score.toFixed(1)}
                  </span>
                </td>
                <td>
                  <span className={"badge " + r.status}>{r.status}</span>
                </td>
                <td>
                  <button aria-label={"Inspect " + r.id} className="plain">
                    <ChevronRight />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!rows.length && <p>No payments match this view.</p>}
    </section>
  );
}
function Overview({ d, rows, open, go, user }) {
  const data = Array.from({ length: 7 }, (_, i) => {
    let date = new Date(Date.now() - (6 - i) * 86400000)
      .toISOString()
      .slice(0, 10);
    return (
      d.trend.find((r) => r.date === date) || {
        date,
        transactions: 0,
        flagged: 0,
      }
    );
  });
  let cursor = 0,
    ring = statuses
      .map((s, i) => {
        let start = cursor;
        cursor += (d.counts[s] / (d.total || 1)) * 100;
        return colors[i] + " " + start + "% " + cursor + "%";
      })
      .join(",");
  return (
    <>
      <div className="cards">
        {[
          [
            "Total transactions",
            d.total,
            money(d.volume) + " in payments",
            ArrowLeftRight,
            "Transactions",
          ],
          [
            "Flagged by model",
            d.flagged,
            ((100 * d.flagged) / (d.total || 1)).toFixed(1) +
              "% of all payments",
            ShieldAlert,
            "Transactions",
          ],
          user.role === "customer"
            ? [
                "Available balance",
                money(user.balance),
                "Simulated funds",
                Wallet,
                "Send money",
              ]
            : [
                "Pending value",
                money(d.held_value),
                "Awaiting a decision",
                Wallet,
                "Review queue",
              ],
          [
            "Open reviews",
            d.pending,
            d.counts.held + " high-risk holds",
            Clock3,
            user.role === "customer" ? "Transactions" : "Review queue",
          ],
        ].map(([t, n, s, I, page], i) => (
          <button className="panel metric" key={t} onClick={() => go(page, t)}>
            <span className="row">
              {t}
              <I
                style={{
                  color: ["#89b8ff", colors[2], colors[0], colors[1]][i],
                }}
              />
            </span>
            <strong>{n}</strong>
            <small>{s}</small>
          </button>
        ))}
      </div>
      <div className="graphs">
        <section className="panel">
          <div className="row">
            <h3>Fraud detection analytics</h3>
            <small>Last 7 days · UTC</small>
          </div>
          <div className="legend">
            <span>Transactions</span>
            <span>Flagged</span>
          </div>
          <Chart data={data} />
        </section>
        <section className="panel">
          <h3>Decision breakdown</h3>
          <div
            className="ring"
            style={{
              background: d.total ? "conic-gradient(" + ring + ")" : "#233449",
            }}
          >
            <div>
              <strong>{d.total}</strong>
              <small>Payments</small>
            </div>
          </div>
          <div className="key">
            {statuses.map((s, i) => (
              <span key={s}>
                <i style={{ background: colors[i] }} />
                {s}
                <b>{d.counts[s]}</b>
              </span>
            ))}
          </div>
        </section>
      </div>
      <Ledger
        title="Recent transactions"
        rows={rows.slice(0, 6)}
        open={open}
        more={() => go("Transactions")}
      />
    </>
  );
}
function MapView({ rows, open }) {
  const [city, select] = state("");
  let group = Object.keys(cities)
    .map((name) => ({ name, list: rows.filter((t) => t.location === name) }))
    .filter((g) => g.list.length);
  return (
    <>
      <section className="panel">
        <div className="row">
          <h3>Payment locations</h3>
          <small>From the latest {rows.length} payments · city centres</small>
        </div>
        <svg className="map" viewBox="0 0 910 448">
          <path d={land} fill="#233e53" stroke="#48657b" strokeWidth=".6" />
          {group.map(({ name, list }) => {
            let [x, y] = proj(cities[name]),
              red = list.some((t) => t.score >= 40);
            return (
              <g
                key={name}
                onClick={() => select(name)}
                style={{ cursor: "pointer" }}
              >
                <circle
                  cx={x}
                  cy={y}
                  r={city === name ? 15 : 10}
                  fill={red ? colors[2] : colors[0]}
                  opacity=".32"
                />
                <circle
                  cx={x}
                  cy={y}
                  r={5}
                  fill={red ? colors[2] : colors[0]}
                />
                <title>
                  {name} · {list.length} payments
                </title>
              </g>
            );
          })}
        </svg>
        <div className="chips">
          <button onClick={() => select("")}>All cities</button>
          {group.map((g) => (
            <button
              className={city === g.name ? "active" : ""}
              key={g.name}
              onClick={() => select(g.name)}
            >
              {g.name} · {g.list.filter((t) => t.score >= 40).length} flagged
            </button>
          ))}
        </div>
      </section>
      <Ledger
        rows={rows.filter((r) => !city || r.location === city).slice(0, 30)}
        open={open}
        title={city || "Latest payments"}
      />
    </>
  );
}
function Case({ t, close, staff, run }) {
  const [answer, set] = state(""),
    [note, write] = state("");
  const requestNum = React.useRef(0);
  async function ask(q) {
    let id = ++requestNum.current;
    try {
      const r = await api("/cases/" + t.id + "?question=" + q);
      if (id === requestNum.current) set(r.answer);
    } catch (e) {
      if (id === requestNum.current) set(e.message);
    }
  }
  effect(() => {
    if (staff) ask("why");
  }, [t.id]);
  return (
    <div className="veil" onClick={close}>
      <aside className="drawer" onClick={(e) => e.stopPropagation()}>
        <div className="row">
          <small>{t.id}</small>
          <button onClick={close} aria-label="Close">
            <X />
          </button>
        </div>
        <h2>{t.merchant}</h2>
        <p>
          {t.customer_name} · {t.location} · {time(t.created_at)}
        </p>
        <div className="row">
          <strong>{money(t.amount)}</strong>
          <span className={"badge " + t.status}>{t.status}</span>
        </div>
        <h3>Risk score · {t.score}/100</h3>
        {t.explanation.map((e) => (
          <div key={e.feature} className="factor">
            <span>{e.feature}</span>
            <i>
              <u
                style={{
                  background: e.impact > 0 ? colors[2] : colors[0],
                  width: Math.min(100, Math.abs(e.impact) * 20) + "%",
                }}
              />
            </i>
            {e.impact.toFixed(2)}
          </div>
        ))}
        <small>
          Log-odds contributions relative to the training mean. Red increases
          risk. Green lowers it.
        </small>
        {staff && (
          <div className="panel assistant">
            <h3>
              <Sparkles /> Investigation assistant
            </h3>
            <div className="chips">
              {[
                ["why", "Explain"],
                ["compare", "Compare models"],
                ["history", "History"],
              ].map(([k, v]) => (
                <button key={k} onClick={() => ask(k)}>
                  {v}
                </button>
              ))}
            </div>
            <p>{answer}</p>
          </div>
        )}
        {t.resolution && <p>Decision note · {t.resolution}</p>}
        {staff && ["held", "review"].includes(t.status) && (
          <>
            <label>
              Reason for decision
              <input
                value={note}
                onChange={(e) => write(e.target.value)}
                placeholder="Enter at least 3 characters"
              />
            </label>
            <div className="chips">
              {["approved", "declined"].map((s) => (
                <button
                  disabled={note.trim().length < 3}
                  key={s}
                  className={s === "approved" ? "primary" : ""}
                  onClick={() =>
                    run(async () => {
                      await api("/transactions/" + t.id + "/review", {
                        decision: s,
                        note,
                      });
                      close();
                      return "Case " + s;
                    })
                  }
                >
                  {s === "approved" ? "Approve" : "Decline"}
                </button>
              ))}
            </div>
          </>
        )}
      </aside>
    </div>
  );
}
function SendMoney({ user, run, open }) {
  const [challenge, set] = state(null),
    [incoming, load] = state([]),
    [merchant, mode] = state(false);
  effect(() => {
    api("/incoming")
      .then(load)
      .catch(() => load([]));
  }, [user.balance]);
  return (
    <div className="graphs">
      <section className="panel">
        <h3>
          <Send /> {merchant ? "Merchant payment" : "Simulated transfer"}
        </h3>
        {!challenge && (
          <div className="chips" style={{ marginTop: 16 }}>
            <button
              className={!merchant ? "active" : ""}
              onClick={() => mode(false)}
            >
              Transfer
            </button>
            <button
              className={merchant ? "active" : ""}
              onClick={() => mode(true)}
            >
              Pay merchant
            </button>
          </div>
        )}
        {!challenge ? (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              let data = Object.fromEntries(new FormData(e.target));
              run(async () => {
                if (merchant) {
                  open(await api("/transactions", data));
                  return;
                }
                set({ ...(await api("/transfers/request", data)), data });
              });
            }}
          >
            {merchant ? (
              <label>
                Merchant name
                <input
                  name="merchant"
                  required
                  defaultValue="City Cafe"
                  maxLength={100}
                />
              </label>
            ) : (
              <>
                <label>
                  Recipient username
                  <input
                    name="recipient"
                    required
                    defaultValue={
                      user.username === "priya" ? "customer" : "priya"
                    }
                  />
                </label>
                <small>Try priya, arjun or customer.</small>
              </>
            )}
            <label>
              Amount in INR
              <input
                name="amount"
                type="number"
                step=".01"
                min="1"
                max="500000"
                defaultValue="500"
                required
              />
            </label>
            <label>
              Payment city
              <select name="location">
                {Object.keys(cities).map((c) => (
                  <option key={c}>{c}</option>
                ))}
              </select>
            </label>
            <label>
              Recent attempts
              <input
                type="number"
                name="attempts"
                min="1"
                max="20"
                defaultValue="1"
              />
            </label>
            {["new_device", "new_location", "night", "international"].map(
              (n) => (
                <label className="check" key={n}>
                  <input type="checkbox" name={n} value="true" />
                  {n.replace("_", " ")}
                </label>
              ),
            )}
            <button className="primary full">
              {merchant
                ? "Submit simulated payment"
                : "Request verification code"}
            </button>
          </form>
        ) : (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              let code = e.target.code.value;
              run(async () => {
                let t = await api("/transfers/confirm", {
                  ref: challenge.ref,
                  code,
                });
                set(null);
                open(t);
              });
            }}
          >
            <p>
              Send {money(challenge.data.amount)} to {challenge.data.recipient}
            </p>
            {challenge.preview ? (
              <div className="panel">
                <small>Local email preview · demo code</small>
                <strong id="otp">{challenge.preview}</strong>
              </div>
            ) : (
              <p>Check your configured email inbox.</p>
            )}
            <label>
              Verification code · valid for 5 minutes
              <input name="code" pattern="[0-9]{6}" required />
            </label>
            <button className="primary full">Confirm transfer</button>
            <button type="button" onClick={() => set(null)}>
              Cancel
            </button>
          </form>
        )}
      </section>
      <section className="panel">
        <small>Available balance</small>
        <strong>{money(user.balance)}</strong>
        <h3>Incoming transfers</h3>
        {incoming.map((r) => (
          <p key={r.id}>
            {r.sender} · {money(r.amount)} · {time(r.created_at)}
          </p>
        ))}
        {!incoming.length && <p>No incoming transfers yet.</p>}
      </section>
    </div>
  );
}
function App() {
  const [user, setUser] = state(null),
    [page, setPage] = state("Overview"),
    [data, save] = state(null),
    [selected, open] = state(null),
    [msg, notify] = state(""),
    [menu, toggle] = state(false),
    [query, search] = state(""),
    [status, filter] = state("all"),
    [live, poll] = state(true),
    [busy, wait] = state(false);
  const staff = user && user.role !== "customer";
  function go(name, metric) {
    setPage(name);
    toggle(false);
    notify("");
    filter(
      metric === "Flagged by model"
        ? "flagged"
        : metric === "Open reviews" && name === "Transactions"
          ? "pending"
          : "all",
    );
    search("");
    window.scrollTo(0, 0);
  }
  async function refresh() {
    if (!key) return;
    const captured = key,
      me = await api("/me");
    const [d, rows, extra] = await Promise.all([
      api("/dashboard"),
      api("/transactions?limit=1000"),
      page === "Model lab"
        ? api("/model")
        : page === "Customers"
          ? api("/customers")
          : page === "Audit log"
            ? api("/audit")
            : page === "Review queue"
              ? Promise.all(
                  ["held", "review"].map((s) =>
                    api("/transactions?limit=1000&status=" + s),
                  ),
                ).then((a) => a.flat().sort((a, b) => b.score - a.score))
              : null,
    ]);
    if (key === captured) {
      setUser(me);
      save({ d, rows, extra, page });
    }
  }
  effect(() => {
    let update = () => refresh().catch((e) => notify(e.message));
    update();
    if (live) {
      let t = setInterval(update, 5000);
      return () => clearInterval(t);
    }
  }, [page, user?.id, live]);
  async function run(fn) {
    if (busy) return;
    wait(true);
    notify("");
    try {
      let message = await fn();
      if (message) notify(message);
      await refresh();
    } catch (e) {
      notify(e.message);
    } finally {
      wait(false);
    }
  }
  if (!user && !key) return <Login enter={setUser} />;
  if (!data)
    return (
      <main className="landing">
        <Brand />
        <p>{msg || "Loading workspace…"}</p>
      </main>
    );
  const { d, rows } = data,
    extra = data.page === page ? data.extra : null;
  const navigation = [
    ["Overview", LayoutDashboard],
    ["Transactions", ArrowLeftRight],
    ...(staff
      ? [
          ["Review queue", ShieldAlert],
          ["Risk map", Globe2],
          ["Simulator", Play],
          ["Model lab", FlaskConical],
          ["Reports", FileText],
        ]
      : [["Send money", Send]]),
    ...(user.role === "admin"
      ? [
          ["Customers", Users],
          ["Audit log", History],
        ]
      : []),
  ];
  const list = (page === "Review queue" ? extra || [] : rows).filter(
    (r) =>
      (status === "all" ||
        r.status === status ||
        (status === "flagged" && r.score >= 40) ||
        (status === "pending" && ["held", "review"].includes(r.status))) &&
      [r.id, r.merchant, r.location, r.customer_name]
        .join(" ")
        .toLowerCase()
        .includes(query.toLowerCase()),
  );
  return (
    <div className="shell">
      <nav className={menu ? "show" : ""}>
        <div className="row">
          <Brand />
          <button className="mobile" onClick={() => toggle(false)}>
            <X />
          </button>
        </div>
        <div className="eyebrow">Workspace</div>
        {navigation.map(([name, Icon]) => (
          <button
            key={name}
            className={page === name ? "active" : ""}
            onClick={() => go(name)}
          >
            <Icon />
            {name}
            {name === "Review queue" && (
              <small className="count">{d.pending}</small>
            )}
          </button>
        ))}
        <footer>
          <b>
            <span className="avatar">{user.name[0]}</span>
            {user.username}
          </b>
          <small>{user.role} · Simulation</small>
          <button
            onClick={async () => {
              try {
                await api("/auth/logout", {});
              } finally {
                sessionStorage.removeItem("fs");
                location.reload();
              }
            }}
          >
            <LogOut />
            Sign out
          </button>
        </footer>
      </nav>
      <main className="workspace">
        <header className="row">
          <div>
            <button
              aria-label="Menu"
              className="mobile"
              onClick={() => toggle(true)}
            >
              <Menu />
            </button>
            <div className="eyebrow">Financial security · Simulation</div>
            <h2>
              {page === "Overview"
                ? staff
                  ? "Fraud monitoring"
                  : "My account"
                : page}
            </h2>
          </div>
          <div className="chips">
            <button onClick={() => poll(!live)} className={live ? "live" : ""}>
              {live && <i className="pulse" />}
              {live ? "Live · 5s" : "Resume live"}
            </button>
            {staff ? (
              <button
                className="primary"
                onClick={() =>
                  run(() => api("/report.pdf", null, "FraudShield.pdf"))
                }
              >
                <Download /> Report
              </button>
            ) : (
              <button className="primary" onClick={() => go("Send money")}>
                <Send /> Send money
              </button>
            )}
          </div>
        </header>
        {page === "Overview" && <Overview {...{ user, d, rows, open, go }} />}
        {["Transactions", "Review queue"].includes(page) && (
          <>
            <div className="filters">
              <input
                value={query}
                onChange={(e) => search(e.target.value)}
                placeholder="Search merchant, ID, city or customer"
              />
              <select value={status} onChange={(e) => filter(e.target.value)}>
                {[
                  "all",
                  ...(page === "Review queue"
                    ? ["review", "held"]
                    : ["flagged", "pending", ...statuses]),
                ].map((s) => (
                  <option key={s} value={s}>
                    {s === "all" ? "All decisions" : s}
                  </option>
                ))}
              </select>
            </div>
            <Ledger
              title={
                page === "Transactions"
                  ? "Latest 1,000 outgoing payments · " + list.length + " shown"
                  : "Pending decisions · " + list.length
              }
              rows={list}
              open={open}
            />
          </>
        )}
        {page === "Risk map" && <MapView {...{ rows, open }} />}
        {page === "Send money" && <SendMoney {...{ user, run, open }} />}
        {page === "Simulator" && (
          <>
            <form
              className="panel"
              onSubmit={(e) => {
                e.preventDefault();
                let body = Object.fromEntries(new FormData(e.target));
                run(async () => {
                  let r = await api("/simulate", body);
                  return r.created + " payments added";
                });
              }}
            >
              <h3>Generate test activity</h3>
              <div className="filters">
                <label>
                  Batch size
                  <input
                    type="number"
                    min="1"
                    max="100"
                    name="count"
                    defaultValue="10"
                    required
                  />
                </label>
                <label>
                  Scenario
                  <select name="scenario">
                    <option value="mixed">Mixed activity</option>
                    <option value="normal">Routine spending</option>
                    <option value="high_risk">High risk</option>
                  </select>
                </label>
              </div>
              <button className="primary" disabled={busy}>
                <Play /> Generate payments
              </button>
            </form>
            <Ledger
              title="Latest activity"
              rows={rows.slice(0, 10)}
              open={open}
            />
          </>
        )}
        {page === "Model lab" && extra && (
          <>
            <section className="panel">
              <h3>Model evaluation</h3>
              <p>
                12,000 synthetic records · 3,000 held out · 40/100 threshold.
                Logistic regression drives payment decisions. Average precision
                summarizes the precision–recall curve.
              </p>
            </section>
            {extra.metrics.map((m) => (
              <section className="panel" key={m.model}>
                <h3>{m.model}</h3>
                <div className="cards">
                  {["precision", "recall", "f1", "pr_auc"].map((k) => (
                    <div key={k}>
                      <small>{k === "pr_auc" ? "Average precision" : k}</small>
                      <strong>{(100 * m[k]).toFixed(1)}%</strong>
                    </div>
                  ))}
                </div>
                <small>
                  True negatives {m.confusion_matrix[0][0]} · False positives{" "}
                  {m.confusion_matrix[0][1]} · False negatives{" "}
                  {m.confusion_matrix[1][0]} · True positives{" "}
                  {m.confusion_matrix[1][1]}
                </small>
              </section>
            ))}
          </>
        )}
        {page === "Reports" && (
          <section className="panel">
            <h3>Full simulation ledger</h3>
            <p>
              Export all {d.total} payments with risk scores, timestamps and
              decisions.
            </p>
            <div className="chips">
              {[
                ["PDF", "/report.pdf"],
                ["CSV", "/export"],
              ].map(([type, url]) => (
                <button
                  key={type}
                  onClick={() =>
                    run(() =>
                      api(url, null, "FraudShield." + type.toLowerCase()),
                    )
                  }
                >
                  <Download />
                  {type}
                </button>
              ))}
            </div>
          </section>
        )}
        {["Customers", "Audit log"].includes(page) && extra && (
          <section className="panel scroll">
            <table>
              <thead>
                <tr>
                  {Object.keys(extra[0] || {}).map((k) => (
                    <th key={k}>{k}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {extra.map((r) => (
                  <tr key={r.id}>
                    {Object.entries(r).map(([k, v]) => (
                      <td key={k}>{k === "balance" ? money(v) : v}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        )}
        {selected && (
          <Case
            key={selected.id}
            t={selected}
            staff={staff}
            run={run}
            close={() => open(null)}
          />
        )}
        {(msg || busy) && (
          <button className="toast" onClick={() => notify("")}>
            {busy ? "Processing…" : msg}
            <X />
          </button>
        )}
      </main>
    </div>
  );
}
fetch("/health")
  .then((r) => r.json())
  .then((r) => {
    window.SHOW_DEMOS = r.demo_shortcuts;
    createRoot(document.getElementById("root")).render(<App />);
  });
