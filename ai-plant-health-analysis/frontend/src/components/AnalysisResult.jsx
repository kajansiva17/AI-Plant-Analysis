export default function AnalysisResult({ result }) {
  if (!result) return null
  return <section className="results" aria-labelledby="results-heading">
    <div className="section-kicker">YOUR ANALYSIS</div>
    <h2 id="results-heading">A closer look at your plant</h2>
    <p className="result-intro">A helpful starting point for understanding what your plant may need.</p>
    {result.image_url && <img src={result.image_url} alt="Plant analyzed in this check" className="history-check-image" />}
    {result.symptom && <p className="result-intro"><strong>Your description:</strong> {result.symptom}</p>}
    <div className="result-grid">
      <article className="result-card plant-summary"><div className="card-icon">🌿</div><h3>Plant information</h3><dl><div><dt>Plant</dt><dd>{result.plant_name}</dd></div><div><dt>Type</dt><dd>{result.plant_type}</dd></div>{result.location && <div><dt>Location</dt><dd>{result.location}</dd></div>}</dl></article>
      <article className="result-card issue-card"><div className="card-icon">◉</div><h3>Possible issue</h3><p className="issue-text">{result.possible_issue}</p><p>{result.explanation}</p></article>
      <article className="result-card suggestions-card"><div className="card-icon">✓</div><h3>Care suggestions</h3><ol>{result.care_suggestions.map((item, index) => <li key={index}><span>{index + 1}</span>{item}</li>)}</ol></article>
      <article className="result-card"><div className="card-icon">✧</div><h3>When to ask an expert</h3><p>{result.expert_advice}</p></article>
    </div>
    <p className="disclaimer">{result.disclaimer}</p>
  </section>
}
