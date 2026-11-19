const usd = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' })

/** Money as the Owner reads it: "$1.84". */
export function money(amount: number): string {
  return usd.format(amount)
}
