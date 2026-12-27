export default function Accounts() {
  return (
    <div>
      <h1 className="text-2xl font-bold">Chart of Accounts</h1>
      <p className="text-gray-600">Asset, liability, equity, income, expense accounts.</p>
      <table className="mt-4 w-full border-collapse border border-gray-200">
        <thead>
          <tr className="bg-gray-100">
            <th className="p-2 border text-left">Code</th>
            <th className="p-2 border text-left">Name</th>
            <th className="p-2 border text-left">Type</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td className="p-2 border">1000</td>
            <td className="p-2 border">Cash</td>
            <td className="p-2 border">Asset</td>
          </tr>
          <tr>
            <td className="p-2 border">4000</td>
            <td className="p-2 border">Sales Revenue</td>
            <td className="p-2 border">Income</td>
          </tr>
          <tr>
            <td className="p-2 border">5000</td>
            <td className="p-2 border">Rent Expense</td>
            <td className="p-2 border">Expense</td>
          </tr>
        </tbody>
      </table>
    </div>
  )
}