import { Plus, Save, X } from 'lucide-react'

export default function PersonForm({ form, errors, editing, onChange, onSubmit, onCancel }) {
  return (
    <section id="person-form" className="form-card person-form" aria-labelledby="person-form-heading">
      <div className="form-heading">
        <div>
          <span className="section-kicker">PEOPLE DIRECTORY</span>
          <h2 id="person-form-heading">{editing ? 'Edit person' : 'Add a person'}</h2>
          <p>Keep names and email addresses together in this browser.</p>
        </div>
      </div>
      <form onSubmit={onSubmit} noValidate>
        <div className="form-grid">
          <div className="field">
            <label htmlFor="person-name">Full Name <span>*</span></label>
            <input id="person-name" name="name" type="text" autoComplete="name" maxLength="100" placeholder="e.g. Kumar" value={form.name} onChange={onChange} aria-invalid={!!errors.name} aria-describedby={errors.name ? 'person-name-error' : undefined} />
            <small id="person-name-error" className="field-error">{errors.name}</small>
          </div>
          <div className="field">
            <label htmlFor="person-email">Email Address <span>*</span></label>
            <input id="person-email" name="email" type="email" autoComplete="email" maxLength="254" placeholder="e.g. kumar@example.com" value={form.email} onChange={onChange} aria-invalid={!!errors.email} aria-describedby={errors.email ? 'person-email-error' : undefined} />
            <small id="person-email-error" className="field-error">{errors.email}</small>
          </div>
        </div>
        <div className="form-footer">
          <p>* Required fields</p>
          <div className="form-buttons">
            {editing && <button className="cancel-button" type="button" onClick={onCancel}><X size={16} aria-hidden="true" /> Cancel</button>}
            <button type="submit">{editing ? <Save size={17} aria-hidden="true" /> : <Plus size={17} aria-hidden="true" />}{editing ? 'Save Changes' : 'Add Person'}</button>
          </div>
        </div>
      </form>
    </section>
  )
}
