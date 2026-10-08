import { ArrowRight, ScanSearch, Sprout, UsersRound } from 'lucide-react'
import { Link } from 'react-router-dom'
import natureBanner from '../assets/tamil-nature-banner.webp'

const features = [
  { to: '/people', title: 'People', description: 'Manage names and email addresses in your personal people directory.', icon: UsersRound },
  { to: '/my-plants', title: 'My Plant', description: 'Keep a small collection of your plants and their details in one place.', icon: Sprout },
  { to: '/plant-check', title: 'Plant Check', description: 'Describe symptoms and receive cautious AI-powered care suggestions.', icon: ScanSearch },
]

export default function Home() {
  return (
    <main id="top">
        <section className="hero" aria-labelledby="hero-heading">
          <div className="shell hero-inner">
            <div className="hero-copy">
              <span className="eyebrow"><span className="eyebrow-dot" /> SMARTER PLANT CARE STARTS HERE</span>
              <h1 id="hero-heading">AI Plant Health <em>Analysis</em></h1>
              <p>Understand your plant's health with AI-powered care suggestions.</p>
              <div className="hero-detail"><span className="hero-detail-line" /> Observe. Understand. Grow.</div>
              <Link className="primary-link" to="/plant-check">Check Your Plant <ArrowRight size={18} aria-hidden="true" /></Link>
            </div>
          </div>
        </section>

        <div className="shell content">
          <section className="features-section" aria-labelledby="features-heading">
            <div className="section-heading"><span className="section-kicker">HOW WE HELP</span><h2 id="features-heading">A little support for every grower</h2><p>Manage people and plants, or check symptoms when something looks different.</p></div>
            <div className="feature-grid">{features.map(({ to, title, description, icon: Icon }) => <Link className="feature-card" to={to} key={to}><span className="feature-icon"><Icon size={25} strokeWidth={1.9} aria-hidden="true" /></span><h3>{title}</h3><p>{description}</p><span className="feature-more">Explore <ArrowRight size={16} aria-hidden="true" /></span></Link>)}</div>
          </section>
          <section className="nature-section" aria-labelledby="nature-heading">
            <div className="nature-heading">
              <span className="section-kicker">CARE FOR WHAT GROWS</span>
              <h2 id="nature-heading">A greener future starts with us</h2>
            </div>
            <figure className="nature-banner">
              <img src={natureBanner} alt="நம் இயற்கை, அதை நாமே பார்த்து காப்போம் — Tamil nature-awareness message beside a young plant" loading="lazy" decoding="async" width="1672" height="941" />
              <figcaption lang="ta">நம் இயற்கை, அதை நாமே பார்த்து காப்போம்</figcaption>
            </figure>
          </section>
        </div>
    </main>
  )
}
