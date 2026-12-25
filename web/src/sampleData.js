// Dữ liệu vay GIẢ LẬP để demo (không phải dữ liệu thật).
// Bộ sinh số có hạt giống cố định nên lần nào nạp cũng ra cùng một bảng.
export function makeSampleCsv(rowCount = 600) {
  let seed = 2026;
  const random = () => {
    seed = (seed * 48271) % 2147483647;
    return seed / 2147483647;
  };
  const pick = (items) => items[Math.floor(random() * items.length)];

  const lines = ["thu_nhap,ty_le_no,lich_su,gioi_tinh,duyet"];
  for (let i = 0; i < rowCount; i += 1) {
    const income = 8 + Math.floor(random() * 43);
    const debt = 5 + Math.floor(random() * 66);
    const history = pick(["Tot", "Kha", "Xau"]);
    const gender = pick(["Nam", "Nu"]);
    let approved = income >= 20 && debt <= 45 && !(history === "Xau" && income < 35);
    // Khoảng 12% nhãn bị đảo để có nhiễu, nhờ vậy thấy được tác dụng của cắt tỉa.
    if (random() < 0.12) approved = !approved;
    lines.push(`${income},${debt},${history},${gender},${approved ? "Co" : "Khong"}`);
  }
  return lines.join("\n");
}
