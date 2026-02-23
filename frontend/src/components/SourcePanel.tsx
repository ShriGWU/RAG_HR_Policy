import { ChatSource } from "./Chat";

type Props = {
  sources: ChatSource[];
};

export default function SourcePanel({ sources }: Props) {
  return (
    <section className="panel sources-panel">
      <header className="sources-header">
        <h2>Sources</h2>
        <span>{sources.length}</span>
      </header>
      {sources.length === 0 ? (
        <p className="subtle">Sources for the latest assistant message will appear here.</p>
      ) : (
        <ul className="source-list">
          {sources.map((src, idx) => (
            <li key={`${src.source_url}-${idx}`} className="source-card">
              <div className="source-meta">
                <strong>{src.company}</strong>
                {src.section_title ? <span>{src.section_title}</span> : null}
                {src.page_range ? <span>{src.page_range}</span> : null}
              </div>
              <p>{src.snippet}</p>
              <a href={src.source_url} target="_blank" rel="noreferrer">
                Open source
              </a>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

