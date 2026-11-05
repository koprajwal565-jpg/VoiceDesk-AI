import {
  ArrowRight,
  ArrowUpRight,
  AudioLines,
  CalendarCheck2,
  Check,
  ChevronDown,
  Clock3,
  GraduationCap,
  Headphones,
  HeartPulse,
  Hotel,
  Menu,
  MessageSquareText,
  PhoneCall,
  ShieldCheck,
  Utensils,
  Workflow,
  X,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

const features = [
  {
    icon: PhoneCall,
    title: 'Always-on call answering',
    text: 'Give every caller a thoughtful first response, even when your team is busy or away.',
  },
  {
    icon: CalendarCheck2,
    title: 'Appointment coordination',
    text: 'Help customers find a time and capture booking details in one continuous conversation.',
  },
  {
    icon: MessageSquareText,
    title: 'Answers grounded in your business',
    text: 'Configure the information and instructions your receptionist should use to help callers.',
  },
  {
    icon: Workflow,
    title: 'A clear handoff to people',
    text: 'Route requests that need personal attention to your team instead of guessing.',
  },
]

const industries = [
  { icon: HeartPulse, name: 'Clinics & healthcare' },
  { icon: Hotel, name: 'Hotels & hospitality' },
  { icon: Utensils, name: 'Restaurants' },
  { icon: GraduationCap, name: 'Education' },
  { icon: Headphones, name: 'Local services' },
]

const faqs = [
  {
    question: 'What is VoiceDesk AI?',
    answer:
      'VoiceDesk AI is being built as a virtual receptionist platform for businesses to answer customer questions, coordinate appointments, and capture requests.',
  },
  {
    question: 'Can I connect my phone number today?',
    answer:
      'Telephone provider integration is not part of this initial release. The product roadmap starts with a browser-based experience before adding compatible telephony providers.',
  },
  {
    question: 'Does VoiceDesk AI make up answers?',
    answer:
      'The intended system uses business-provided information and hands off uncertain requests. AI and knowledge-base features are still under development and are not enabled in this release.',
  },
  {
    question: 'Is there a free plan?',
    answer:
      'Billing is not implemented yet. You can create a development account to explore the current product foundation without a subscription.',
  },
]
const currentYear = new Date().getFullYear()

export function LandingPage() {
  const [menuOpen, setMenuOpen] = useState(false)

  useEffect(() => {
    if (!menuOpen) return
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setMenuOpen(false)
    }
    window.addEventListener('keydown', closeOnEscape)
    return () => window.removeEventListener('keydown', closeOnEscape)
  }, [menuOpen])

  return (
    <div className="marketing">
      <header className="marketing-header">
        <Link className="brand" to="/" aria-label="VoiceDesk AI home">
          <span className="brand-mark"><AudioLines size={20} /></span>
          <span>voicedesk<span className="brand-ai">.ai</span></span>
        </Link>
        <button className="mobile-menu-toggle" aria-expanded={menuOpen} aria-controls="marketing-navigation" aria-label={menuOpen ? 'Close navigation' : 'Open navigation'} onClick={() => setMenuOpen(!menuOpen)}>
          <span className="sr-only">Toggle navigation</span>
          {menuOpen ? <X size={21} /> : <Menu size={21} />}
        </button>
        <nav id="marketing-navigation" className={menuOpen ? 'marketing-nav open' : 'marketing-nav'} aria-label="Main navigation">
          <a href="#product" onClick={() => setMenuOpen(false)}>Product</a>
          <a href="#how-it-works" onClick={() => setMenuOpen(false)}>How it works</a>
          <a href="#industries" onClick={() => setMenuOpen(false)}>For business</a>
          <a href="#pricing" onClick={() => setMenuOpen(false)}>Pricing</a>
          <a href="#faq" onClick={() => setMenuOpen(false)}>FAQ</a>
          <a href="#contact" onClick={() => setMenuOpen(false)}>Contact</a>
          <span className="nav-actions">
            <Link to="/login" className="nav-login">Log in</Link>
            <Link to="/signup" className="button button-dark button-small">Get started <ArrowRight size={15} /></Link>
          </span>
        </nav>
      </header>

      <main>
        <section className="landing-hero">
          <div className="hero-content">
            <div className="announcement"><span className="announcement-dot" /> Early access · Workspace foundation available <ArrowUpRight size={14} /></div>
            <h1>A warmer first hello for <span>every customer.</span></h1>
            <p className="hero-description">
              Set up your business profile, customer records, appointments, and receptionist preferences in one workspace.
              AI voice answering is in development and is not connected yet.
            </p>
            <div className="hero-cta">
              <Link to="/signup" className="button button-dark">Get started <ArrowRight size={17} /></Link>
              <a href="#product" className="button button-light">Explore features</a>
            </div>
            <div className="hero-footnote"><ShieldCheck size={16} /> Your workspace is available now; voice answering is still in development</div>
          </div>
          <div className="hero-visual" aria-label="Illustrative product preview">
            <div className="visual-orbit orbit-one" />
            <div className="visual-orbit orbit-two" />
            <div className="voice-card">
              <div className="voice-card-top"><span className="live-indicator" /> RECEPTIONIST PREVIEW <span className="preview-tag">Illustrative</span></div>
              <div className="voice-person">
                <div className="avatar">V</div>
                <div><strong>VoiceDesk</strong><small>Virtual receptionist</small></div>
                <div className="waveform" aria-hidden="true"><i /><i /><i /><i /><i /><i /><i /><i /><i /></div>
              </div>
              <div className="sample-message agent-message">Hello, thanks for calling Northside. How can I help today?</div>
              <div className="sample-message caller-message">I’d like to book a consultation.</div>
              <div className="preview-action"><CalendarCheck2 size={17} /><span><b>Appointment request</b><small>Details captured for the team</small></span><Check size={18} /></div>
              <div className="voice-card-bottom"><Clock3 size={14} /> A concept preview — voice services are not connected yet</div>
            </div>
            <div className="floating-note note-top"><span className="note-icon"><PhoneCall size={16} /></span><span><b>Every call matters</b><small>Meet the caller with care</small></span></div>
            <div className="floating-note note-bottom"><span className="note-icon note-teal"><CalendarCheck2 size={17} /></span><span><b>Appointments, simplified</b><small>Keep requests organized</small></span></div>
          </div>
        </section>

        <section className="trust-strip" aria-label="Product principles">
          <span><Check size={15} /> Business-specific knowledge</span>
          <span><Check size={15} /> Clear human handoff</span>
          <span><Check size={15} /> Designed for real workflows</span>
        </section>

        <section className="section-block" id="product">
          <div className="section-heading">
            <span className="section-eyebrow">Product direction · Capabilities in development</span>
            <h2>Make room for the work<br />that matters most.</h2>
            <p>Let your receptionist handle the first hello while your team focuses on the people in front of them.</p>
          </div>
          <div className="feature-grid">
            {features.map(({ icon: Icon, title, text }) => (
              <article className="feature-card" key={title}>
                <span className="feature-icon"><Icon size={20} /></span>
                <h3>{title}</h3>
                <p>{text}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="how-section" id="how-it-works">
          <div className="how-copy">
            <span className="section-eyebrow">Simple by design</span>
            <h2>From hello to<br />helpful in three steps.</h2>
            <p>Set up the details once. VoiceDesk AI can then use your business information to guide customer conversations.</p>
            <Link to="/signup" className="text-link">Create your workspace <ArrowRight size={16} /></Link>
          </div>
          <div className="steps-list">
            <article><span className="step-number">01</span><div><h3>Share your business details</h3><p>Add your services, hours, and the answers customers ask for most.</p></div></article>
            <article><span className="step-number">02</span><div><h3>Shape your receptionist</h3><p>Choose its greeting, personality, and when a person should step in.</p></div></article>
            <article><span className="step-number">03</span><div><h3>Keep every request moving</h3><p>Review conversations and requests together in your business workspace.</p></div></article>
          </div>
        </section>

        <section className="industry-section" id="industries">
          <div className="section-heading">
            <span className="section-eyebrow">Made for people-facing businesses</span>
            <h2>One more helping hand,<br />across every industry.</h2>
          </div>
          <div className="industry-list">
            {industries.map(({ icon: Icon, name }) => <div className="industry-item" key={name}><Icon size={21} /><span>{name}</span></div>)}
          </div>
          <p className="industry-note">Configure business details and workflows around the way your team works.</p>
        </section>

        <section className="product-preview-section">
          <div className="preview-copy">
            <span className="section-eyebrow">Your business, in one place</span>
            <h2>A calmer view of<br />what’s coming in.</h2>
            <p>Bring receptionist settings, customer requests, and appointments into a single workspace built for your team.</p>
            <ul className="check-list"><li><Check size={17} /> Configure how your receptionist greets callers</li><li><Check size={17} /> Keep business information close at hand</li><li><Check size={17} /> See real activity as your business gets started</li></ul>
            <Link to="/signup" className="text-link">Set up your business <ArrowRight size={16} /></Link>
          </div>
          <div className="dashboard-preview" aria-label="Illustrative dashboard preview">
            <div className="preview-window-bar"><span /><span /><span /><small>Workspace preview · Illustrative</small></div>
            <div className="preview-window-content">
              <aside className="preview-sidebar"><div className="preview-logo">V</div><div className="preview-nav-active" /><div /><div /><div /><div /></aside>
              <div className="preview-main"><div className="preview-welcome">Workspace overview</div><div className="preview-skeleton wide" /><div className="preview-metrics"><span /><span /><span /></div><div className="preview-skeleton chart" /><div className="preview-skeleton row" /><div className="preview-skeleton row short" /></div>
            </div>
            <div className="preview-caption"><span><span className="caption-dot" /> PRODUCT CONCEPT</span><small>Illustrative interface, not live data</small></div>
          </div>
        </section>

        <section className="faq-section" id="faq">
          <div className="faq-heading"><span className="section-eyebrow">Questions, answered</span><h2>Good to know.</h2><p>Some features are still being built. Here’s where things stand.</p></div>
          <div className="faq-list">
            {faqs.map(({ question, answer }) => <details key={question}><summary>{question}<ChevronDown size={18} /></summary><p>{answer}</p></details>)}
          </div>
        </section>

        <section className="pricing-section" id="pricing">
          <div className="section-heading">
            <span className="section-eyebrow">Plans & pricing</span>
            <h2>Clear plans, when billing is ready.</h2>
            <p>We are not accepting payments or offering paid plans yet. Pricing will be published before billing launches.</p>
          </div>
          <article className="pricing-card">
            <span className="coming-soon-pill">Coming soon</span>
            <h3>VoiceDesk AI plans</h3>
            <p>Explore the current workspace without a subscription while we complete the product experience.</p>
            <ul className="check-list">
              <li><Check size={17} /> Business profile and working hours</li>
              <li><Check size={17} /> Customer and appointment management</li>
              <li><Check size={17} /> Receptionist preferences and FAQs</li>
            </ul>
            <Link to="/signup" className="button button-dark">Explore the workspace <ArrowRight size={16} /></Link>
          </article>
        </section>

        <section className="contact-section" id="contact">
          <div>
            <span className="section-eyebrow">Contact</span>
            <h2>Have a question about the workspace?</h2>
            <p>Get in touch with the VoiceDesk team. Voice and billing are not available yet.</p>
          </div>
          <a className="button button-light" href="mailto:support@voicedesk.ai">Email support <ArrowUpRight size={16} /></a>
        </section>

        <section className="final-cta">
          <div><span className="section-eyebrow">A better first hello starts here</span><h2>Make every first hello count.</h2><p>Create your workspace and start shaping how your business welcomes customers.</p></div>
          <Link to="/signup" className="button button-white">Get started <ArrowRight size={17} /></Link>
        </section>
      </main>

      <footer className="site-footer">
        <Link className="brand" to="/"><span className="brand-mark"><AudioLines size={19} /></span><span>voicedesk<span className="brand-ai">.ai</span></span></Link>
        <p>Thoughtful conversations, for every business.</p>
        <div className="footer-links"><a href="#product">Product</a><a href="#pricing">Pricing</a><a href="#contact">Contact</a><Link to="/login">Log in</Link><Link to="/signup">Get started</Link></div>
        <small>© {currentYear} VoiceDesk AI. Billing and voice services are not yet available.</small>
      </footer>
    </div>
  )
}
