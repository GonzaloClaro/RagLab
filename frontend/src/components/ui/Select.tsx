import clsx from 'clsx';

interface SelectProps {
  value: string;
  onChange: (value: string) => void;
  options: { value: string; label: string }[];
  label?: string;
  className?: string;
}

export default function Select({ value, onChange, options, label, className }: SelectProps) {
  return (
    <div className={className}>
      {label && <label className="block text-sm font-medium text-gray-700 mb-1">{label}</label>}
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className={clsx(
          'block w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm',
          'focus:border-primary-500 focus:ring-1 focus:ring-primary-500 focus:outline-none'
        )}
      >
        {options.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
      </select>
    </div>
  );
}
