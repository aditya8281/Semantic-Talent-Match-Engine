interface ErrorMessageProps {
  message: string;
  onDismiss?: () => void;
}

export default function ErrorMessage({ message, onDismiss }: ErrorMessageProps) {
  return (
    <div role="alert" className="p-4 bg-red-50 border border-red-200 rounded-xl flex items-start gap-4 animate-fadeIn">
      <span className="flex-shrink-0 w-6 h-6 rounded-full bg-red-100 flex items-center justify-center text-red-500 text-xs font-bold" aria-hidden="true">
        !
      </span>
      <p className="text-sm text-red-700 flex-1 pt-0.5">{message}</p>
      {onDismiss && (
        <button
          onClick={onDismiss}
          aria-label="Dismiss error"
          className="flex-shrink-0 text-red-400 hover:text-red-600 text-sm font-medium pt-0.5 transition-colors"
        >
          Dismiss
        </button>
      )}
    </div>
  );
}
