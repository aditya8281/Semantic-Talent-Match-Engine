interface ErrorMessageProps {
  message: string;
  onDismiss?: () => void;
}

export default function ErrorMessage({ message, onDismiss }: ErrorMessageProps) {
  return (
    <div role="alert" className="mt-4 p-3 bg-red-50 border border-red-200 rounded-lg flex items-start gap-2">
      <span className="text-red-500 font-bold" aria-hidden="true">!</span>
      <p className="text-sm text-red-700 flex-1">{message}</p>
      {onDismiss && (
        <button onClick={onDismiss} aria-label="Dismiss error" className="text-red-400 hover:text-red-600 text-sm font-medium">
          Dismiss
        </button>
      )}
    </div>
  );
}
