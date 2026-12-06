import { useEffect, useState } from "react";
import { Explorer } from "./components/Explorer";
import { Findings } from "./components/Findings";
import { Hero } from "./components/Hero";
import { Pipeline } from "./components/Pipeline";
import { Results } from "./components/Results";
import type { SiteData } from "./types";

export function App() {
  const [data, setData] = useState<SiteData | null>(null);
  const [error, setError] = useState("");
  const [theme, setTheme] = useState(document.documentElement.dataset.theme === "dark" ? "dark" : "light");

  useEffect(() => {
    let gone = false;
    fetch("/data/site.json")
      .then((response) => {
        if (!response.ok) throw new Error(`site data ${response.status}`);
        return response.json() as Promise<SiteData>;
      })
      .then((site) => {
        if (!gone) setData(site);
      })
      .catch((reason: unknown) => {
        if (!gone) setError(reason instanceof Error ? reason.message : "Could not load site data");
      });
    return () => {
      gone = true;
    };
  }, []);

  function toggleTheme() {
    const next = theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("blindspot-theme", next);
    setTheme(next);
  }

  return (
    <>
      <a className="skip" href="#tasks">
        Skip to tasks
      </a>
      <header className="wrap top">
        <a className="word" href="#top">
          Blindspot
        </a>
        <nav className="nav" aria-label="Page">
          <a href="#pipeline">Pipeline</a>
          <a href="#tasks">Tasks</a>
          <a href="#results">Results</a>
          <a href="#findings">Findings</a>
          <button className="theme" type="button" onClick={toggleTheme}>
            {theme === "dark" ? "Light" : "Dark"}
          </button>
        </nav>
      </header>
      <main id="top">
        {error ? <p className="wrap">{error}</p> : null}
        {data ? (
          <>
            <Hero hero={data.hero} />
            <Pipeline pipeline={data.pipeline} />
            <Explorer data={data} />
            <Results data={data} />
            <Findings data={data} />
            <footer className="footer wrap">
              <p>
                Answers come from getBoundingClientRect and getComputedStyle. Contrast uses WCAG luminance with a 4.5:1
                fail line. Tap targets fail under 44px. A pixel check confirms the flaw is in the PNG. No model writes
                the answer key.
              </p>
              <p>
                Validation {data.validation.passed} passed, {data.validation.failed} failed, of {data.validation.pages}{" "}
                pages.
              </p>
              <p>Repo: https://github.com/Hariti076/blindspot</p>
              <p className="credit">Designed and built by Hariti</p>
            </footer>
          </>
        ) : error ? null : (
          <p className="wrap">Loading measured tasks.</p>
        )}
      </main>
    </>
  );
}
