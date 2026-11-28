type Item = Readonly<{ cents: number; quantity: number }>;

export function total(items: readonly Item[]): number {
  return items.reduce((sum, item) => sum + item.cents * item.quantity, 0);
}

const cases: readonly [readonly Item[], number][] = [
  [[], 0],
  [[{ cents: 125, quantity: 2 }], 250],
  [[{ cents: 100, quantity: 3 }, { cents: 25, quantity: 2 }], 350],
];
for (const [items, expected] of cases) {
  if (total(items) !== expected) throw new Error('TypeScript consumer assertion failed');
}
console.log('TYPESCRIPT_CONSUMER_OK assertions=3');
