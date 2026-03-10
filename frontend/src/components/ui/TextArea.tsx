import clsx from 'clsx';

interface TextAreaProps {
  value: string;
  onChange?: (value: string) => void;
  label?: string;
  placeholder?: string;
  rows?: number;
  readOnly?: boolean;
  className?: string;
  mono?: boolean;
}

export default function TextArea({
  value,
  onChange,
  label,
  placeholder,
  rows = 4,
  readOnly = false,
  className,
  mono = false,
}: TextAreaProps) {
  return (
    <div className={className}>
      {label && <label className="block text-sm font-medium text-gray-700 mb-1">{label}</label>}
      <textarea
        value={value}
        onChange={onChange ? (e) => onChange(e.target.value) : undefined}
        placeholder={placeholder}
        rows={rows}
        readOnly={readOnly}
        className={clsx(
          'block w-full rounded-lg border border-gray-300 px-3 py-2 text-sm',
          'focus:border-primary-500 focus:ring-1 focus:ring-primary-500 focus:outline-none',
          readOnly && 'bg-gray-50 cursor-default',
          mono && 'font-mono text-xs'
        )}
      />
    </div>
  );
}
