import { useEffect, useState } from 'react'

interface Employee { id: number; employee_id: string; first_name: string; last_name: string; designation: string; basic_salary: string }

export default function Payroll() {
  const [rows, setRows] = useState<Employee[]>([])
  useEffect(() => {
    fetch('/api/payroll/employees/', { credentials: 'same-origin' }).then((response) => response.json()).then((data) => setRows(data.employees ?? []))
  }, [])
  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-4">Payroll</h1>
      <p className="text-gray-600">Employees and payroll records.</p>
      <table className="mt-4 w-full border border-gray-200"><thead><tr className="bg-gray-100"><th className="p-2 border text-left">Employee ID</th><th className="p-2 border text-left">Name</th><th className="p-2 border text-left">Designation</th><th className="p-2 border text-left">Basic Salary</th></tr></thead><tbody>{rows.map((row) => <tr key={row.id}><td className="p-2 border">{row.employee_id}</td><td className="p-2 border">{row.first_name} {row.last_name}</td><td className="p-2 border">{row.designation}</td><td className="p-2 border">₨ {row.basic_salary}</td></tr>)}</tbody></table>
    </div>
  )
}