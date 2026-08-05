export default function Loading() {
  return (
    <div aria-busy="true" aria-label="Se încarcă datele" className="space-y-8">
      <div className="space-y-4"><div className="skeleton h-3 w-32" /><div className="skeleton h-12 max-w-xl" /><div className="skeleton h-5 max-w-2xl" /></div>
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">{Array.from({ length: 5 }).map((_, index) => <div className="skeleton h-44" key={index} />)}</div>
      <div className="skeleton h-80" />
    </div>
  );
}
