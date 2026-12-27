
import { useEffect, useState } from "react";
import axios from "axios";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  LayoutDashboard,
  ShoppingBag,
  MapPin,
  Moon,
  Sun,
  FlaskConical,
  TrendingUp,
  Users,
  Clock3,
  IndianRupee,
  RefreshCw,
  Truck,
  Store,
  Sparkles,
  MessageCircle,
  Trash2,
} from "lucide-react";

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";

import "./App.css";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

/* PIXEL CITY */

function PixelCity({ isNight, setIsNight }) {
  return (
    <div className={`pixel-city ${isNight ? "night-city" : "day-city"}`}>

      <button
        className="city-toggle"
        onClick={() => setIsNight(!isNight)}
      >
        {isNight ? "☀️ Switch to Day" : "🌙 Switch to Night"}
      </button>

      <div className="pixel-sun" />

      <div className="pixel-cloud cloud-one" />
      <div className="pixel-cloud cloud-two" />

      <div className="city-scene">

        <div className="pixel-tree tree-one">
          <div className="tree-top" />
          <div className="tree-trunk" />
        </div>

        <div className="pixel-building building-one">
          <div className="building-roof" />
          <div className="building-window" />
          <div className="building-door" />
          <div className="building-sign">PIZZA</div>
        </div>

        <div className="pixel-building building-two">
          <div className="building-roof" />
          <div className="building-window" />
          <div className="building-door" />
          <div className="building-sign">CAFE</div>
        </div>

        <div className="pixel-building building-three">
          <div className="building-roof" />
          <div className="building-window" />
          <div className="building-door" />
          <div className="building-sign">ZIPTO</div>
        </div>

        <div className="pixel-tree tree-two">
          <div className="tree-top" />
          <div className="tree-trunk" />
        </div>

        {/* Floating food parcels */}

        <div className="floating-parcel parcel-one">Z</div>
        <div className="floating-parcel parcel-two">Z</div>
        <div className="delivery-label">NEW ORDER!</div>

        {/* Delivery road */}
        {/* Floating food parcels */}
        <div className="floating-parcel parcel-one">Z</div>
        <div className="floating-parcel parcel-two">Z</div>
        <div className="delivery-label">NEW ORDER!</div>

        <div className="pixel-road">

          <div className="road-line" />

          <div className="pixel-scooter">
            <div className="scooter-box">Z</div>
            <div className="scooter-body" />
            <div className="scooter-wheel wheel-left" />
            <div className="scooter-wheel wheel-right" />
          </div>

        </div>
      </div>

      <div className="city-caption">
        <span className="caption-dot" />
        {isNight
          ? "ZIPPTOPIA · MIDNIGHT DISTRICT"
          : "ZIPPTOPIA · DAY DISTRICT"}
      </div>

    </div>
  );
}

/* MAIN APP */

function App() {

  const [kpis, setKpis] = useState(null);
  const [cities, setCities] = useState([]);
  const [timeData, setTimeData] = useState([]);
  const [margin, setMargin] = useState(null);
  const [repeatRate, setRepeatRate] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [isNight, setIsNight] = useState(false);
  const [isDarkMode, setIsDarkMode] = useState(() => {
    return localStorage.getItem("zippto-theme") === "dark";
  });

  useEffect(() => {
    localStorage.setItem(
      "zippto-theme",
      isDarkMode ? "dark" : "light"
    );
  }, [isDarkMode]);
  const [activePage, setActivePage] = useState("overview");

  const [filters, setFilters] = useState({
    city: "All",
    hour_band: "All",
    week: "All",
    experiment_group: "All",
  });

  const [chatMessages, setChatMessages] = useState([
    {
      role: "assistant",
      content: "Hey! I'm Zippto AI 👋 Ask me anything about Zippto's business performance."
    }
  ]);

  const [chatInput, setChatInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const [chatError, setChatError] = useState("");
  const [nightBehaviour, setNightBehaviour] = useState(null);
  const [nightForecast, setNightForecast] = useState(null);
  
  const [filterOptions, setFilterOptions] = useState({
    weeks: [],
    cities: [],
    experiment_groups: [],
  });
  /* FETCH DASHBOARD DATA */

  const loadDashboard = async () => {
    try {
      setLoading(true);
      setError("");

      const [k, c, t, m, options, repeat] = await Promise.all([
        axios.get(`${API}/api/kpis`, { params: filters }),
        axios.get(`${API}/api/city-performance`, { params: filters }),
        axios.get(`${API}/api/time-performance`, { params: filters }),
        axios.get(`${API}/api/contribution-margin`, { params: filters }),
        axios.get(`${API}/api/filter-options`),
        axios.get(`${API}/api/repeat-rate`, { params: filters }),
      ]);

      setKpis(k.data);
      setCities(c.data);
      setTimeData(t.data);
      setMargin(m.data);

      setFilterOptions(options.data);
      setRepeatRate(repeat.data);

    } catch (err) {
      setError("Unable to connect to the analytics API.");
      console.error(err);

    } finally {
      setLoading(false);
    }
  };
  
  const fetchBonusAnalytics = async () => {
    try {
      const [behaviour, forecast] = await Promise.all([
        axios.get(`${API}/api/night-customer-behaviour`),
        axios.get(`${API}/api/night-demand-forecast`),
      ]);

      setNightBehaviour(behaviour.data);
      setNightForecast(forecast.data);

    } catch (err) {
      console.error("Bonus analytics error:", err);
    }
  };
  const sendChatMessage = async () => {
    const question = chatInput.trim();

    if (!question || chatLoading) return;

    setChatMessages((prev) => [
      ...prev,
      { role: "user", content: question }
    ]);

    setChatInput("");
    setChatError("");
    setChatLoading(true);

    try {
      const response = await fetch(`${API}/api/ai-chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question })
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to get a response.");
      }

      setChatMessages((prev) => [
        ...prev,
        { role: "assistant", content: data.answer }
      ]);
    } catch (error) {
      setChatError(error.message || "Something went wrong. Please try again.");
    } finally {
      setChatLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
    fetchBonusAnalytics();
  }, [filters]);

  /* FORMATTING */

  const formatINR = (value) =>
    new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency: "INR",
      maximumFractionDigits: 0,
    }).format(value || 0);

  /* LOADING AND ERROR */

  if (loading) {
    return (
      <div className="loading">
        Building your Zipptopia city...
      </div>
    );
  }

  if (error) {
    return (
      <div className="loading">
        {error}
        <button onClick={loadDashboard}>Retry</button>
      </div>
    );
  }

  const nightMargin =
    margin?.night_final_economics?.final_margin_per_order;

  /* KPI CARDS */

  const cards = [
    {
      title: "Total Orders",
      value: kpis.total_orders.toLocaleString("en-IN"),
      icon: ShoppingBag,
      note: "Across 16 weeks",
      color: "yellow",
    },
    {
      title: "Total GMV",
      value: formatINR(kpis.total_gmv),
      icon: IndianRupee,
      note: "Gross merchandise value",
      color: "green",
    },
    {
      title: "Average Order Value",
      value: formatINR(kpis.average_order_value),
      icon: TrendingUp,
      note: "Per delivered order",
      color: "blue",
    },
    {
      title: "Repeat Customer Rate",
      value: repeatRate
        ? `${repeatRate.repeat_rate}%`
        : "—",
      icon: Users,
      note: `${repeatRate?.repeat_customers ?? 0} repeat customers`,
      color: "b"
    },
    {
      title: "Night Orders",
      value: kpis.night_orders.toLocaleString("en-IN"),
      icon: Moon,
      note: "12 AM – 4 AM",
      color: "mint",
    },
    {
      title: "Night Order Share",
      value: `${((kpis.night_orders / kpis.total_orders) * 100).toFixed(2)}%`,
      icon: Moon,
      note: "Share of total delivered orders",
      color: "mint",
    },
  ];

  /* PAGE TITLES */

  const pageTitles = {
    overview: "City Overview",
    cities: "City Performance",
    night: "Night Operations",
    experiment: "Experiment Lab",
  };

  return (

    <div className={`app-layout ${isDarkMode ? "dark-theme" : "light-theme"}`}>

      {/* SIDEBAR */}

      <aside className="sidebar">

        <div className="brand">
          <div className="brand-icon">Z</div>
          <span>
            zippto<span className="brand-period">.</span>
          </span>
        </div>

        <div className="world-label">
          YOUR DELIVERY WORLD
        </div>

        <p className="nav-label">WORKSPACE</p>

        <nav>

          <button
            className={`nav-item ${
              activePage === "overview" ? "active" : ""
            }`}
            onClick={() => setActivePage("overview")}
          >
            <LayoutDashboard size={18} />
            Overview
          </button>

          <button
            className={`nav-item ${
              activePage === "cities" ? "active" : ""
            }`}
            onClick={() => setActivePage("cities")}
          >
            <MapPin size={18} />
            City Performance
          </button>

          <button
            className={`nav-item ${
              activePage === "night" ? "active" : ""
            }`}
            onClick={() => setActivePage("night")}
          >
            <Moon size={18} />
            Night Operations
          </button>

          <button
            className={`nav-item ${
              activePage === "experiment" ? "active" : ""
            }`}
            onClick={() => setActivePage("experiment")}
          >
            <FlaskConical size={18} />
            Experiment
          </button>
          <button
            className={`nav-item ${
              activePage === "ai-chat" ? "active" : ""
            }`}
            onClick={() => setActivePage("ai-chat")}
          >
            <MessageCircle size={18} />
            AI Data Chat
          </button>
        </nav>

        <div className="sidebar-city">
          <div className="sidebar-city-icon">🏡</div>

          <div>
            <strong>Zipptopia</strong>
            <span>Analytics world</span>
          </div>
        </div>

        <div className="sidebar-bottom">
          <div className="status-dot" />
          API Connected
        </div>

      </aside>

      {/* MAIN CONTENT */}

      <main className="main-content">


      {/* TOPBAR */}
      <header className="topbar">

        <div>
          <p className="breadcrumb">
            Zipptopia / Dashboard / {pageTitles[activePage]}
          </p>

          <h1>{pageTitles[activePage]}</h1>
        </div>

        <div className="topbar-actions">

          <button
            className="theme-toggle"
            onClick={() => setIsDarkMode(!isDarkMode)}
            aria-label={isDarkMode ? "Switch to light mode" : "Switch to dark mode"}
            title={isDarkMode ? "Switch to light mode" : "Switch to dark mode"}
          >
            {isDarkMode ? (
              <>
                <Sun size={17} />
                <span>Light Mode</span>
              </>
            ) : (
              <>
                <Moon size={17} />
                <span>Dark Mode</span>
              </>
            )}
          </button>

          <button
            className="refresh-button"
            onClick={loadDashboard}
          >
            <RefreshCw size={15} />
            Refresh data
          </button>
          <div
            className={`api-status ${
              loading ? "checking" : error ? "disconnected" : "connected"
            }`}
          >
            <span className="api-status-dot"></span>
            {loading
              ? "Connecting..."
              : error
              ? "API Disconnected"
              : "API Connected"}
          </div>

        </div>

      </header>

      <div className="filter-bar">
        <div className="filter-control">
          <label>City</label>
          <select
            value={filters.city}
            onChange={(e) =>
              setFilters(prev => ({ ...prev, city: e.target.value }))
            }
          >
            <option value="All">All Cities</option>
            {filterOptions.cities.map(city => (
              <option key={city} value={city}>{city}</option>
            ))}
          </select>
        </div>

        <div className="filter-control">
          <label>Hour Band</label>
          <select
            value={filters.hour_band}
            onChange={(e) =>
              setFilters(prev => ({ ...prev, hour_band: e.target.value }))
            }
          >
            <option value="All">All Hours</option>
            <option value="Night">Night (00–03)</option>
            <option value="Early Morning">Early Morning (04–05)</option>
            <option value="Day">Day (06–21)</option>
            <option value="Late Evening">Late Evening (22–23)</option>
          </select>
        </div>

        <div className="filter-control">
          <label>Week</label>
          <select
            value={filters.week}
            onChange={(e) =>
              setFilters(prev => ({ ...prev, week: e.target.value }))
            }
          >
            <option value="All">All Weeks</option>
            {filterOptions.weeks.map(week => (
              <option key={week} value={week}>Week of {week}</option>
            ))}
          </select>
        </div>

        <div className="filter-control">
          <label>Experiment Group</label>
          <select
            value={filters.experiment_group}
            onChange={(e) =>
              setFilters(prev => ({ ...prev, experiment_group: e.target.value }))
            }
          >
            <option value="All">All Groups</option>
            {filterOptions.experiment_groups.map(group => (
              <option key={group} value={group}>{group}</option>
            ))}
          </select>
        </div>
      </div>

        {/* OVERVIEW PAGE */}

        {activePage === "overview" && (
          <>
            <section className="welcome-section">
              <div className="welcome-copy">
                <div className="welcome-tag">
                  <Sparkles size={14} />
                  YOUR CITY IS THRIVING
                </div>

                <h2>Welcome to Zipptopia!</h2>

                <p>
                  Every order tells a story. Explore your delivery
                  world and discover what's happening across your cities.
                </p>

                <div className="welcome-meta">
                  <span>
                    <Store size={15} />
                    Restaurant network
                  </span>

                  <span>
                    <Truck size={15} />
                    Delivery operations
                  </span>
                </div>

                <div className="welcome-stats">
                  <div>
                    <strong>{cities.length}</strong>
                    <span>Active cities</span>
                  </div>

                  <div>
                    <strong>16</strong>
                    <span>Weeks tracked</span>
                  </div>

                  <div>
                    <strong>
                      {kpis.total_orders.toLocaleString("en-IN")}
                    </strong>
                    <span>Delivered orders</span>
                  </div>
                </div>
              </div>

              <PixelCity
                isNight={isNight}
                setIsNight={setIsNight}
              />
            </section>

            <div className="section-heading overview-heading">
              <div>
                <span className="section-eyebrow">
                  YOUR DELIVERY WORLD
                </span>
                <h2>The City Scoreboard</h2>
                <p>Here's how Zippto performed over the last 16 weeks.</p>
              </div>

              <span className="date-label">
                <Clock3 size={13} />
                16-week performance
              </span>
            </div>

            <section className="kpi-grid">
              {cards.map((card, index) => {
                const Icon = card.icon;

                return (
                  <div
                    className={`kpi-card ${card.color} overview-kpi`}
                    key={card.title}
                  >
                    <div className="kpi-top">
                      <span>{card.title}</span>

                      <div className="kpi-icon">
                        <Icon size={19} />
                      </div>
                    </div>

                    <h3>{card.value}</h3>
                    <p>{card.note}</p>

                    <div className="kpi-bottom">
                      <span className="kpi-number">
                        0{index + 1}
                      </span>
                      <span>ZIPPTOPIA STAT</span>
                    </div>
                  </div>
                );
              })}
            </section>
            <section className="bonus-analytics-section">
              <div className="section-heading">
                <div>
                  <span className="section-eyebrow">
                    BONUS INTELLIGENCE
                  </span>
                  <h2>Night Owl Insights</h2>
                  <p>Explore customer behaviour and predict night demand.</p>
                </div>
              </div>

              <div className="bonus-grid">
                <div className="bonus-card">
                  <div className="bonus-card-top">
                    <span>🌙 Night Customer Behaviour</span>
                    <Users size={20} />
                  </div>

                  <h3>
                    {nightBehaviour
                      ? `${nightBehaviour.daytime_overlap_percentage}%`
                      : "—"}
                  </h3>

                  <p>
                    Night customers who also order during daytime
                  </p>

                  <small>
                    {nightBehaviour?.also_daytime_customers?.toLocaleString("en-IN") ?? "—"}
                    {" "}of{" "}
                    {nightBehaviour?.night_customers?.toLocaleString("en-IN") ?? "—"}
                    {" "}customers
                  </small>
                </div>

                <div className="bonus-card">
                  <div className="bonus-card-top">
                    <span>📈 Night Demand Forecast</span>
                    <TrendingUp size={20} />
                  </div>

                  <h3>
                    {nightForecast
                      ? nightForecast.moving_average_forecast.toLocaleString("en-IN")
                      : "—"}
                  </h3>

                  <p>
                    Forecasted night orders for the next week
                  </p>

                  <small>
                    Linear trend forecast:{" "}
                    {nightForecast?.linear_trend_forecast?.toLocaleString("en-IN") ?? "—"}
                    {" "}orders
                  </small>
                </div>
              </div>
            </section>

          </>
        )}

        {/* CITY PERFORMANCE PAGE */}

        {activePage === "cities" && (

          <>

            <div className="page-intro">

              <span className="section-eyebrow">
                EXPLORE YOUR NEIGHBOURHOODS
              </span>

              <h2>City Performance 🏙️</h2>

              <p>
                Discover how each city contributes to Zippto's business.
              </p>

            </div>

            <div className="panel">

              <div className="panel-heading">

                <div>
                  <span className="panel-kicker">
                    NEIGHBOURHOOD REPORT
                  </span>

                  <h3>GMV Contribution by City</h3>

                  <p>16-week city performance</p>
                </div>

                <div className="panel-icon green-icon">
                  <MapPin size={19} />
                </div>

              </div>

              <ResponsiveContainer width="100%" height={350}>

                <BarChart
                  data={cities}
                  margin={{
                    top: 10,
                    right: 20,
                    left: 15,
                    bottom: 5,
                  }}
                >

                  <CartesianGrid
                    strokeDasharray="3 3"
                    vertical={false}
                    stroke="#E8EDE8"
                  />

                  <XAxis
                    dataKey="city"
                    tick={{ fontSize: 12 }}
                  />

                  <YAxis
                    tickFormatter={(v) =>
                      `₹${(v / 1000000).toFixed(0)}M`
                    }
                    tick={{ fontSize: 11 }}
                  />

                  <Tooltip
                    formatter={(v) => formatINR(v)}
                  />

                  <Bar
                    dataKey="total_gmv"
                    fill="#527F9F"
                    radius={[6, 6, 0, 0]}
                  />

                </BarChart>

              </ResponsiveContainer>

            </div>

            {/* CITY LEADERBOARD */}

            <div className="panel city-data-panel">

              <div className="panel-heading">
                <div>
                  <span className="panel-kicker">
                    {filters.city === "All" ? "CITY RANKINGS" : "CITY OVERVIEW"}
                  </span>

                  <h3>
                    {filters.city === "All"
                      ? "🏙️ The Neighbourhood Leaderboard"
                      : `📍 ${filters.city} Snapshot`}
                  </h3>

                  <p>
                    {filters.city === "All"
                      ? "Discover which cities are powering Zippto"
                      : `Performance overview for ${filters.city} based on the selected filters.`}
                  </p>
                </div>
              </div>

              <div className="city-highlight-grid">

                <div className="city-highlight-card">
                  <span>
                    {filters.city === "All"
                      ? "🏆 TOP PERFORMING CITY"
                      : "📍 SELECTED CITY"}
                  </span>

                  <h2>
                    {filters.city === "All"
                      ? [...cities].sort(
                          (a, b) => b.total_gmv - a.total_gmv
                        )[0]?.city
                      : filters.city}
                  </h2>

                  <p>
                    {filters.city === "All"
                      ? "Highest GMV contribution"
                      : "Viewing selected city performance"}
                  </p>
                </div>

                <div className="city-highlight-card">
                  <span>💰 HIGHEST ORDER VALUE</span>
                  <h2>
                    {formatINR(
                      Math.max(...cities.map(city => city.average_order_value))
                    )}
                  </h2>
                  <p>
                    {[...cities].sort(
                      (a, b) => b.average_order_value - a.average_order_value
                    )[0]?.city}
                  </p>
                </div>

              </div>

              <div className="city-leaderboard">

                <div className="leaderboard-heading">
                  <span>RANK & CITY</span>
                  <span>TOTAL ORDERS</span>
                  <span>GMV CONTRIBUTION</span>
                </div>

                {[...cities]
                  .sort((a, b) => b.total_gmv - a.total_gmv)
                  .map((city, index) => {

                    const maxGMV = Math.max(
                      ...cities.map(item => item.total_gmv)
                    );

                    return (
                      <div
                        className={`leaderboard-row ${filters.city === city.city ? "selected-city" : ""}`}
                        key={city.city}
                        onClick={() => {
                          setFilters(prev => ({
                            ...prev,
                            city: prev.city === city.city ? "All" : city.city
                          }));
                          setActivePage("overview");
                        }}
                        title={`Click to view ${city.city} analytics`}
                        style={{ cursor: "pointer" }}
                      >

                        <div className="leaderboard-city">
                          <span className="city-rank">
                            {index === 0 ? "👑" : `0${index + 1}`}
                          </span>

                          <div>
                            <strong>{city.city}</strong>
                            <small>
                              AOV: {formatINR(city.average_order_value)}
                            </small>
                          </div>
                        </div>

                        <strong className="leaderboard-orders">
                          {city.total_orders?.toLocaleString("en-IN")}
                        </strong>

                        <div className="leaderboard-gmv">
                          <strong>{formatINR(city.total_gmv)}</strong>

                          <div className="city-progress-track">
                            <div
                              className="city-progress-fill"
                              style={{
                                width: `${(city.total_gmv / maxGMV) * 100}%`
                              }}
                            />
                          </div>
                        </div>

                      </div>
                    );
                  })}

              </div>

            </div>

          </>

        )}


        {/* NIGHT OPERATIONS PAGE */}
        {activePage === "night" && (
          <>
            <section className="night-hero">
              <div className="night-hero-copy">
                <span className="section-eyebrow">🌙 AFTER DARK OPERATIONS</span>
                <h2>Welcome to the Midnight District</h2>
                <p>
                  When the city lights up, delivery never sleeps.
                  Explore night-time demand, service levels and profitability.
                </p>

                <div className="night-hero-tags">
                  <span><Clock3 size={14} /> Night shift analytics</span>
                  <span><Truck size={14} /> Delivery performance</span>
                </div>
              </div>

              <div className="night-hero-art">
                <div className="night-moon">☾</div>
                <div className="night-star star-one">✦</div>
                <div className="night-star star-two">✧</div>
                <div className="night-building building-one" />
                <div className="night-building building-two" />
                <div className="night-building building-three" />
                <div className="night-road">
                  <span>ZIPPTOPIA</span>
                </div>
                <div className="night-delivery">🛵</div>
              </div>
            </section>

            <div className="section-heading night-section-heading">
              <div>
                <span className="section-eyebrow">SHIFT OVERVIEW</span>
                <h2>Life after dark</h2>
                <p>How the night shift compares with daytime operations.</p>
              </div>
              <span className="date-label">
                {filters.city === "All" ? "All Cities" : filters.city}
                {" · "}
                {filters.week === "All" ? "16-week performance" : `Week of ${filters.week}`}
              </span>
            </div>

            <section className="night-summary-grid">
              <div className="night-summary-card">
                <span className="summary-label">NIGHT ORDERS</span>
                <strong>
                  {timeData.find((x) => x.time_category === "Night")
                    ?.total_orders.toLocaleString("en-IN") ?? "—"}
                </strong>
                <span className="summary-caption">Orders handled after dark</span>
              </div>

              <div className="night-summary-card">
                <span className="summary-label">NIGHT AOV</span>
                <strong>
                  {formatINR(
                    timeData.find((x) => x.time_category === "Night")
                      ?.average_order_value
                  )}
                </strong>
                <span className="summary-caption">Average order value</span>
              </div>

              <div className="night-summary-card">
                <span className="summary-label">NIGHT ON-TIME RATE</span>
                <strong>
                  {timeData.find((x) => x.time_category === "Night")
                    ?.on_time_percentage ?? "—"}%
                </strong>
                <span className="summary-caption">Orders delivered on time</span>
              </div>
            </section>

            <div className="panel night-performance-panel">
              <div className="panel-heading">
                <div>
                  <span className="panel-kicker">DAY & NIGHT DISTRICT</span>
                  <h3>Two shifts. One city.</h3>
                  <p>Compare order volume, average order value and service levels.</p>
                </div>
                <div className="panel-icon blue-icon">
                  <Clock3 size={19} />
                </div>
              </div>
              
              {/* Night Order Share */}
              <div className="night-share-card">
                <div>
                  <span>Night Order Share</span>
                  <strong>
                    {kpis && kpis.total_orders
                      ? `${((kpis.night_orders / kpis.total_orders) * 100).toFixed(2)}%`
                      : "—"}
                  </strong>
                </div>
                <span className="night-share-note">
                  Of all delivered orders placed between 12 AM – 4 AM
                </span>
              </div>
              {timeData.map((item) => (
                <div className="time-row night-time-row" key={item.time_category}>
                  <div className="time-title">
                    <span>{item.time_category === "Night" ? "🌙 Night Shift" : "☀️ Day Shift"}</span>
                    <strong>{item.total_orders.toLocaleString("en-IN")}</strong>
                  </div>

                  <div className="progress-track night-progress-track">
                    <div
                      className={`progress-fill ${
                        item.time_category === "Night" ? "night-fill" : ""
                      }`}
                      style={{
                        width: `${
                          (item.total_orders /
                            Math.max(...timeData.map((x) => x.total_orders))) * 100
                        }%`,
                      }}
                    />
                  </div>

                  <div className="time-stats">
                    <span>AOV: {formatINR(item.average_order_value)}</span>
                    <span>On-time: {item.on_time_percentage}%</span>
                  </div>
                </div>
              ))}
            </div>

            <div className="section-heading night-section-heading">
              <div>
                <span className="section-eyebrow">ECONOMICS ZONE</span>
                <h2>Is the night shift profitable?</h2>
                <p>Contribution margin after applicable operating costs.</p>
              </div>
            </div>

            <section className="night-economics-grid">
              <div className="night-economics-card day-economics">
                <span className="economics-icon">☀️</span>
                <span className="summary-label">DAY CONTRIBUTION / ORDER</span>
                <strong>₹97.17</strong>
                <span className="economics-caption">Positive contribution</span>
              </div>

              <div className="night-economics-card night-economics">
                <span className="economics-icon">🌙</span>
                <span className="summary-label">NIGHT CONTRIBUTION / ORDER</span>
                <strong className="negative">
                  {Number(nightMargin).toLocaleString("en-IN", {
                    style: "currency",
                    currency: "INR",
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2,
                  })}
                </strong>
                <span className="economics-caption">After fixed night-store costs</span>
              </div>
            </section>

            <div className="night-insight">
              <div className="insight-icon">💡</div>
              <div>
                <strong>The Midnight District insight</strong>
                <p>
                  Night operations have a different cost structure. Although
                  service levels are stronger, fixed store costs affect the
                  final contribution margin. Improving demand alone may not
                  be enough to make the shift profitable.
                </p>
              </div>
            </div>
          </>
        )}

        {/* EXPERIMENT PAGE */}
        {activePage === "experiment" && (
         <>
            {/* EXPERIMENT INTRODUCTION */}
            <section className="experiment-hero">
              <div className="experiment-hero-copy">
                <span className="section-eyebrow">🧪 SPECIAL MISSION · EXPERIMENT LAB</span>
                <h2>Testing the power of free delivery</h2>
                <p>
                  Can removing delivery fees encourage customers to order
                  more frequently at night? We ran a controlled experiment
                  to understand its impact on customer behaviour and business
                  profitability.
                </p>
                <div className="experiment-tags">
                  <span><FlaskConical size={14} /> Controlled experiment</span>
                  <span><Clock3 size={14} /> Night-time orders</span>
                </div>
              </div>

              <div className="experiment-hero-art">
                <div className="experiment-flask">⚗️</div>
                <span className="experiment-bubble bubble-one">+</span>
                <span className="experiment-bubble bubble-two">✦</span>
                <span className="experiment-bubble bubble-three">+</span>
                <div className="experiment-platform">
                  <span>EXPERIMENT IN PROGRESS</span>
                </div>
              </div>
            </section>

            {/* WHY WE RAN THE EXPERIMENT */}
            <div className="experiment-section-heading">
              <span className="section-eyebrow">THE RESEARCH QUESTION</span>
              <h2>What were we trying to find out?</h2>
            </div>

            <div className="experiment-context">
              <p>
                Night-time orders represent an opportunity to grow demand,
                but delivery costs and fixed store expenses can make this
                period less profitable. We wanted to test whether offering
                free delivery could encourage more customers to place night
                orders, and whether the additional demand would justify the
                cost of waiving delivery fees.
              </p>
            </div>

            {/* EXPERIMENT DESIGN */}
            <div className="experiment-section-heading">
              <span className="section-eyebrow">HOW WE TESTED IT</span>
              <h2>Two groups. One hypothesis.</h2>
              <p>Customers were assigned to control and treatment groups.</p>
            </div>

            <section className="experiment-groups">
              <div className="experiment-group-card control-group">
                <div className="group-card-top">
                  <span className="group-label">GROUP A</span>
                  <span className="group-badge">CONTROL</span>
                </div>
                <div className="group-symbol">🛍️</div>
                <h3>Standard experience</h3>
                <p>
                  Customers continued to pay the standard delivery fee
                  on their night-time orders.
                </p>
                <strong>20,902 assigned users</strong>
              </div>

              <div className="experiment-group-card treatment-group">
                <div className="group-card-top">
                  <span className="group-label">GROUP B</span>
                  <span className="group-badge">TREATMENT</span>
                </div>
                <div className="group-symbol">🎁</div>
                <h3>Free delivery offer</h3>
                <p>
                  Customers received free delivery on eligible night-time
                  orders to test whether removing the fee increased demand.
                </p>
                <strong>21,098 assigned users</strong>
              </div>
            </section>

            {/* EXPERIMENT RESULTS */}
            <div className="experiment-section-heading">
              <span className="section-eyebrow">THE RESULTS</span>
              <h2>Did free delivery work?</h2>
              <p>Measured differences between the two experiment groups.</p>
            </div>

            <section className="experiment-result-grid">
              <div className="experiment-result-card">
                <span className="result-label">NIGHT ORDERS / USER</span>
                <strong className="result-positive">+14.85%</strong>
                <p>Treatment group lift over control</p>
              </div>

              <div className="experiment-result-card">
                <span className="result-label">CONTROL CONVERSION</span>
                <strong>21.18%</strong>
                <p>Standard delivery fee group</p>
              </div>

              <div className="experiment-result-card">
                <span className="result-label">TREATMENT CONVERSION</span>
                <strong>21.53%</strong>
                <p>Free delivery group</p>
              </div>

              <div className="experiment-result-card">
                <span className="result-label">STATISTICAL SIGNIFICANCE</span>
                <strong className="result-positive">p &lt; 0.001</strong>
                <p>Observed order-frequency lift</p>
              </div>
            </section>

            {/* GROUP COMPARISON */}
            <div className="panel experiment-comparison-panel">
              <div className="panel-heading">
                <div>
                  <span className="panel-kicker">CUSTOMER BEHAVIOUR</span>
                  <h3>Control vs Treatment</h3>
                  <p>Night orders and conversion performance</p>
                </div>
                <div className="panel-icon yellow-icon">
                  <TrendingUp size={19} />
                </div>
              </div>

              <div className="experiment-metric-row">
                <div>
                  <span>Night orders per user</span>
                  <p>Control: 0.6501</p>
                </div>
                <strong>0.7467</strong>
              </div>

              <div className="experiment-metric-row">
                <div>
                  <span>Conversion rate</span>
                  <p>Control: 21.18%</p>
                </div>
                <strong>21.53%</strong>
              </div>

              <div className="experiment-metric-row">
                <div>
                  <span>Average order value</span>
                  <p>Control: ₹474.54</p>
                </div>
                <strong>₹475.54</strong>
              </div>

              <div className="experiment-significance">
                <span>✓</span>
                <p>
                  The increase in night orders per user was statistically
                  significant (p = 1.66 × 10⁻¹⁰).
                </p>
              </div>
            </div>

            {/* FINANCIAL IMPACT */}
            <div className="experiment-section-heading">
              <span className="section-eyebrow">THE BUSINESS IMPACT</span>
              <h2>More orders, but at what cost?</h2>
              <p>Demand growth needs to be evaluated alongside contribution.</p>
            </div>

            <section className="experiment-finance-grid">
              <div className="experiment-finance-card">
                <span className="finance-label">CONTROL CONTRIBUTION / ORDER</span>
                <strong>₹61.99</strong>
                <p>Standard delivery fee group</p>
              </div>

              <div className="experiment-finance-card">
                <span className="finance-label">TREATMENT CONTRIBUTION / ORDER</span>
                <strong className="result-negative">₹37.26</strong>
                <p>Free delivery group</p>
              </div>

              <div className="experiment-finance-card">
                <span className="finance-label">CONTROL CONTRIBUTION / USER</span>
                <strong>₹40.30</strong>
                <p>Contribution per assigned user</p>
              </div>

              <div className="experiment-finance-card">
                <span className="finance-label">TREATMENT CONTRIBUTION / USER</span>
                <strong className="result-negative">₹27.82</strong>
                <p>Contribution per assigned user</p>
              </div>
            </section>

            <div className="experiment-warning">
              <div className="warning-symbol">!</div>
              <div>
                <strong>The profitability trade-off</strong>
                <p>
                  The treatment group generated more night orders, but
                  contribution per assigned user was approximately 30.97%
                  lower. Delivery fees collected in the control group were
                  ₹339,725, compared with ₹0 in the treatment group.
                </p>
              </div>
            </div>

            {/* EXPERIMENT QUALITY */}
            <div className="experiment-section-heading">
              <span className="section-eyebrow">VALIDATING THE EXPERIMENT</span>
              <h2>Was the experiment balanced?</h2>
            </div>

            <div className="experiment-validation">
              <div className="validation-item">
                <span className="validation-status">✓</span>
                <div>
                  <strong>City distribution</strong>
                  <p>
                    No statistically significant difference detected
                    between groups (p = 0.4925).
                  </p>
                </div>
              </div>

              <div className="validation-item validation-caution">
                <span className="validation-status">!</span>
                <div>
                  <strong>Signup tenure</strong>
                  <p>
                    A statistically significant difference was observed
                    (p = 0.008847). Consider adjusting for signup tenure
                    and city in further analysis.
                  </p>
                </div>
              </div>
            </div>

            {/* FINAL RECOMMENDATION */}
            <div className="experiment-conclusion">
              <span className="section-eyebrow">MISSION DEBRIEF</span>
              <h2>What should Zipptopia do next?</h2>
              <p>
                Free delivery successfully increased night-time order
                frequency, but the improvement did not translate into
                stronger contribution economics. Instead of rolling out
                unconditional free delivery, Zipptopia should explore
                targeted offers or minimum-order thresholds and evaluate
                whether they can generate incremental demand without
                sacrificing contribution.
              </p>
              <div className="conclusion-tag">
                <Sparkles size={15} />
                Demand improved. Profitability needs optimisation.
              </div>
            </div>
          </>
        )}
        {activePage === "ai-chat" && (
          <section className="panel">
            <div className="panel-heading">
              <div>
                <span className="panel-kicker">ZIPPTOPIA INTELLIGENCE</span>
                <h2>Ask Zippto AI</h2>
                <p>Your AI-powered analytics assistant</p>
              </div>
              <div className="panel-icon">
                <MessageCircle size={22} />
              </div>
            </div>

            <div className="ai-chat-box">
              <div className="chat-toolbar">
                <span>💬 Your conversation</span>

                <button
                  onClick={() => {
                    setChatMessages([
                      {
                        role: "assistant",
                        content: "Hey! I'm Zippto AI 👋 Ask me anything about Zippto's business performance."
                      }
                    ]);
                    setChatInput("");
                    setChatError("");
                  }}
                >
                  <Trash2 size={15} /> Clear chat
                </button>
              </div>
              <div className="ai-suggestions">
                <p>✨ Try asking:</p>
                {[
                  "Compare day and night performance",
                  "Which city is least profitable at night?",
                  "What is the night repeat customer rate?",
                  "How did the free delivery experiment perform?",
                  "Compare day and night refund rates"
                ].map((question, index) => (
                  <button
                    key={index}
                    onClick={() => setChatInput(question)}
                  >
                    {question}
                  </button>
                ))}
              </div>
              <div className="ai-messages">
                {chatMessages.map((message, index) => (
                  <div
                    key={index}
                    className={`chat-message ${message.role}`}
                  >
                    <div className="chat-avatar">
                      {message.role === "assistant" ? "🤖" : "👤"}
                    </div>
                    <div className="chat-bubble markdown-content">
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>
                        {message.content}
                      </ReactMarkdown>
                    </div>
                  </div>
                ))}

                {chatLoading && (
                  <div className="chat-message assistant">
                    <div className="chat-avatar">🤖</div>
                    <div className="chat-bubble typing">
                      Zippto AI is thinking...
                    </div>
                  </div>
                )}
              </div>

              {chatError && (
                <p className="chat-error">{chatError}</p>
              )}

              <div className="ai-input-row">
                <input
                  type="text"
                  placeholder="Ask about night orders, AOV, contribution..."
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") sendChatMessage();
                  }}
                  disabled={chatLoading}
                />

                <button
                  className="primary-button"
                  onClick={sendChatMessage}
                  disabled={chatLoading || !chatInput.trim()}
                >
                  {chatLoading ? "Thinking..." : "Ask AI"}
                </button>
              </div>
            </div>
          </section>
        )}      

        {/* FOOTER */}

        <footer>

          <span className="footer-mark">Z</span>

          Zippto Analytics · Built for the curious minds of Zipptopia

        </footer>

      </main>

    </div>

  );
}

export default App;
