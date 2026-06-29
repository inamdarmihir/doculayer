import React from 'react';
import clsx from 'clsx';
import Link from '@docusaurus/Link';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import Layout from '@theme/Layout';
import styles from './index.module.css';

const FEATURES = [
  {
    icon: '🚫',
    title: 'Zero Hallucination',
    body: 'Every byte returned is verbatim from the fetched URL. DocuLayer never generates a single word — no paraphrasing, no summarizing, no drift.',
  },
  {
    icon: '⚡',
    title: 'llms.txt First',
    body: 'For packages that publish an llms.txt index, DocuLayer fetches only the 1–3 pages most relevant to your query instead of crawling hundreds of pages.',
  },
  {
    icon: '💾',
    title: 'Zero Storage',
    body: 'All fetched pages live in a process-local TTL cache. No database, no files, no persistence. Privacy-safe by design.',
  },
  {
    icon: '🔌',
    title: 'MCP Native',
    body: 'Four MCP tools work immediately in Claude Code, Cursor, VS Code, Windsurf, and Zed. One command to wire up any IDE.',
  },
  {
    icon: '📦',
    title: 'Python Library',
    body: 'Use search() and fetch() inline in any async Python application — no separate server process required.',
  },
  {
    icon: '🔍',
    title: 'BM25, No ML',
    body: 'Section ranking uses BM25Okapi — deterministic, zero-dependency, and correct for exact API name lookup.',
  },
];

function FeatureCard({ icon, title, body }) {
  return (
    <div className={styles.featureCard}>
      <div className={styles.featureIcon}>{icon}</div>
      <h3 className={styles.featureTitle}>{title}</h3>
      <p className={styles.featureBody}>{body}</p>
    </div>
  );
}

function HeroBanner() {
  const { siteConfig } = useDocusaurusContext();
  return (
    <header className={clsx('hero hero--primary', styles.heroBanner)}>
      <div className="container">
        <pre>{`  ██████╗  ██████╗  ██████╗██╗   ██╗██╗      █████╗ ██╗   ██╗███████╗██████╗
  ██╔══██╗██╔═══██╗██╔════╝██║   ██║██║     ██╔══██╗╚██╗ ██╔╝██╔════╝██╔══██╗
  ██║  ██║██║   ██║██║     ██║   ██║██║     ███████║ ╚████╔╝ █████╗  ██████╔╝
  ██║  ██║██║   ██║██║     ██║   ██║██║     ██╔══██║  ╚██╔╝  ██╔══╝  ██╔══██╗
  ██████╔╝╚██████╔╝╚██████╗╚██████╔╝███████╗██║  ██║   ██║   ███████╗██║  ██║
  ╚═════╝  ╚═════╝  ╚═════╝ ╚═════╝ ╚══════╝╚═╝  ╚═╝   ╚═╝   ╚══════╝╚═╝  ╚═╝`}</pre>
        <p className="hero__subtitle">{siteConfig.tagline}</p>
        <div className={styles.badges}>
          <img alt="PyPI" src="https://img.shields.io/pypi/v/doculayer?color=0a7bca&label=PyPI&logo=pypi&logoColor=white" />
          <img alt="Python" src="https://img.shields.io/pypi/pyversions/doculayer?logo=python&logoColor=white&label=Python" />
          <img alt="License" src="https://img.shields.io/badge/License-Apache%202.0-blue?logo=apache&logoColor=white" />
          <img alt="MCP" src="https://img.shields.io/badge/MCP-Compatible-6f42c1?logo=claude&logoColor=white" />
          <img alt="Downloads" src="https://img.shields.io/pypi/dm/doculayer?color=2ea44f&label=Downloads&logo=pypi&logoColor=white" />
        </div>
        <div className={styles.buttons}>
          <Link className="button button--primary button--lg" to="/docs/intro">
            Get Started &rarr;
          </Link>
          <Link className="button button--secondary button--lg" to="/docs/tools">
            MCP Tools
          </Link>
          <Link className="button button--secondary button--lg" href="https://github.com/inamdarmihir/doculyayer">
            GitHub
          </Link>
        </div>
      </div>
    </header>
  );
}

function QuickInstall() {
  return (
    <section className={styles.quickInstall}>
      <div className="container">
        <h2>30-Second Install</h2>
        <div className={styles.codeSteps}>
          <div className={styles.codeStep}>
            <span className={styles.stepNum}>1</span>
            <code>pip install doculayer</code>
          </div>
          <div className={styles.codeStep}>
            <span className={styles.stepNum}>2</span>
            <code>doculayer setup</code>
          </div>
          <div className={styles.codeStep}>
            <span className={styles.stepNum}>3</span>
            <span className={styles.stepText}>Restart your IDE — four tools appear immediately.</span>
          </div>
        </div>
      </div>
    </section>
  );
}

export default function Home() {
  return (
    <Layout
      title="The live documentation layer for AI agents"
      description="DocuLayer fetches live documentation verbatim for AI agents — no hallucination, no stale docs, zero disk storage."
    >
      <HeroBanner />
      <main>
        <section className={styles.featuresSection}>
          <div className={styles.featuresGrid}>
            {FEATURES.map((f) => (
              <FeatureCard key={f.title} {...f} />
            ))}
          </div>
        </section>

        <QuickInstall />

        <section className={styles.pipelineSection}>
          <div className="container">
            <h2>How It Works</h2>
            <pre className={styles.pipeline}>{`Your agent  (Claude, Cursor, Codex, any MCP client…)
    │   "what parameters does httpx.AsyncClient.get() take?"
    ▼
┌──────────────────────────────────────────────────────────────┐
│  DocuLayer                                                   │
│  resolve_identifier  →  shortcut table / PyPI / npm         │
│  discover_llms_txt   →  targeted page index (when present)  │
│  keyword score       →  fetch only relevant pages           │
│  DocParser  (HTML → Markdown, heading split)                │
│  DocSearcher  (BM25 — no ML, no embeddings)                 │
│  TTLCache  (in-memory only — zero disk writes)              │
└──────────────────────────────────────────────────────────────┘
    │   verbatim section + source URL + "fetched 3s ago"
    ▼
LLM  —  reads real docs, answers correctly`}</pre>
            <p className={styles.pipelineNote}>
              <strong>No embeddings. No vector store. No ML inference. No generated text.</strong>
            </p>
          </div>
        </section>

        <section className={styles.ctaSection}>
          <div className="container">
            <h2>Ready to eliminate hallucination?</h2>
            <p>Install DocuLayer in 30 seconds and give your AI agent access to live, verbatim documentation.</p>
            <div className={styles.ctaButtons}>
              <Link className="button button--primary button--lg" to="/docs/intro">
                Read the Docs
              </Link>
              <Link className="button button--secondary button--lg" href="https://pypi.org/project/doculayer/">
                View on PyPI
              </Link>
            </div>
          </div>
        </section>
      </main>
    </Layout>
  );
}
