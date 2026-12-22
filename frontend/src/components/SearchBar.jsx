import Icon from './Icon.jsx'
export default function SearchBar({ value, onChange, placeholder = 'Search…' }) {
  return (
    <label className="search-bar">
      <Icon name="search" />
      <input value={value} placeholder={placeholder} onChange={(e) => onChange(e.target.value)} />
    </label>
  )
}
