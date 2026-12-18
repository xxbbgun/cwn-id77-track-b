"use client";
export default function ReportDate({ date }: { date: string }) {
  return (
    <label>วันที่ (เวลาไทย, ตามวันที่ส่งภาพ):{" "}
      <input type="date" data-testid="report-date" defaultValue={date}
        onChange={(e) => { if (e.target.value) location.href = `/report?date=${e.target.value}`; }} />
    </label>
  );
}
