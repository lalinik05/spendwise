export default function Footer() {
  return (
    <footer className="border-t border-zinc-200 dark:border-zinc-800 py-6 mt-auto">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 text-center text-sm text-zinc-500 dark:text-zinc-400">
        © {new Date().getFullYear()} SpendWise — Smart Fintech Expense Intelligence
      </div>
    </footer>
  );
}
