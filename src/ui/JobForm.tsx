import { useState, type FormEvent } from 'react'
import { Play } from 'lucide-react'
import { crew, specialists, type Job, type Specialist } from '../inspection/model'
type Draft = Omit<Job, 'id' | 'created'>
export function JobForm({ submit, initial, defaults }: { submit: (job: Draft) => void; initial?: Job; defaults?: Specialist[] }) {
  const [roles, setRoles] = useState<Specialist[]>(initial?.roles ?? defaults ?? [...specialists])
  const [error, setError] = useState('')
  function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const data = new FormData(e.currentTarget)
    const field = (s: string) => String(data.get(s) ?? '').trim()
    let url: URL
    try {
      url = new URL(field('target'))
      if (!['https:', 'http:'].includes(url.protocol) || url.username || url.password) throw Error()
    } catch {
      setError('Enter an HTTP or HTTPS URL without credentials.')
      return
    }
    if (!roles.length || !field('name') || !field('goals') || !field('description')) {
      setError('Enter a job name, description and goal, and choose at least one inspection.')
      return
    }
    submit({
      name: field('name'),
      url: url.href,
      description: field('description'),
      goals: field('goals'),
      roles,
      fixture: field('fixture') === 'corrected' ? 'corrected' : 'broken',
    })
  }
  return (
    <form className="job-form" onSubmit={save}>
      <p className="notice">
        Demo mode uses a scripted storefront fixture. Your target URL and goals are saved as job
        details on this device.
      </p>
      <label>
        Job name
        <input
          name="name"
          required
          maxLength={80}
          placeholder="Storefront release check"
          defaultValue={initial?.name}
        />
      </label>
      <label>
        Target URL
        <input
          name="target"
          type="url"
          required
          placeholder="https://staging.example.com"
          defaultValue={initial?.url}
        />
      </label>
      <label>
        App description
        <input
          name="description"
          required
          maxLength={200}
          placeholder="An online store for everyday goods"
          defaultValue={initial?.description}
        />
      </label>
      <label>
        Test objectives
        <textarea
          name="goals"
          required
          maxLength={500}
          rows={2}
          placeholder="Check checkout and the mobile shopping experience"
          defaultValue={initial?.goals}
        />
      </label>
      <fieldset>
        <legend>Inspection crew</legend>
        {specialists.map((role) => (
          <label className="checkrow" key={role}>
            <input
              type="checkbox"
              checked={roles.includes(role)}
              onChange={(e) =>
                setRoles(e.target.checked ? [...roles, role] : roles.filter((r) => r !== role))
              }
            />
            {crew[role].name} · {crew[role].role}
          </label>
        ))}
      </fieldset>
      <label>
        Demo fixture
        <select name="fixture" defaultValue={initial?.fixture ?? 'broken'}>
          <option value="broken">Storefront with known issues</option>
          <option value="corrected">Corrected storefront</option>
        </select>
      </label>
      <label className="checkrow">
        <input type="checkbox" required />
        I’m authorized to test this target.
      </label>
      {error && <p role="alert">{error}</p>}
      <button className="primary justify-center" type="submit">
        <Play size={15} />
        Start demo service
      </button>
    </form>
  )
}
