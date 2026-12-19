const $ = id => document.getElementById(id);
const bits = [2, 4, 8];

function resetResults() {
  for (const n of bits) {
    for (const prefix of ["a", "b", "r"]) {
      const cell = $(prefix + n);
      cell.textContent = "—";
      cell.className = "";
    }
  }
}
function status(text, error = false) {
  $("status").textContent = text;
  $("status").classList.toggle("error", error);
}
async function calculate(file) {
  if (file.size > 5 * 1024 * 1024) throw Error("Файл більший за 5 МіБ.");
  const response = await fetch("/api/hash", {
    method: "POST", headers: {"Content-Type":"application/octet-stream"},
    body: await file.arrayBuffer()
  });
  const data = await response.json();
  if (!response.ok) throw Error(data.error);
  return data.digests;
}
for (const key of ["original", "candidate"]) {
  $(key).addEventListener("change", () => {
    const file = $(key).files[0];
    $(key + "Name").textContent = file ? file.name + " — " + file.size + " байт" : "Файл не вибрано";
    resetResults();
    status("Натисніть «Обчислити та порівняти».");
  });
}
$("calculate").onclick = async () => {
  resetResults();
  const a = $("original").files[0], b = $("candidate").files[0];
  if (!a && !b) return status("Виберіть хоча б один файл.", true);
  for (const id of ["calculate","clear","original","candidate"]) $(id).disabled = true;
  try {
    const first = a ? await calculate(a) : null;
    const second = b ? await calculate(b) : null;
    for (const n of bits) {
      $("a"+n).textContent = first ? first[n] : "—";
      $("b"+n).textContent = second ? second[n] : "—";
      if (first && second) {
        const equal = first[n] === second[n];
        $("r"+n).textContent = equal ? "Збіг" : "Не збігається";
        $("r"+n).className = equal ? "equal" : "different";
      }
    }
    status(first && second ? "Порівняння завершено. Збіг коротких дайджестів не доводить, що файли однакові." : "Дайджести обчислено.");
  } catch (error) { status(error.message, true); }
  finally { for (const id of ["calculate","clear","original","candidate"]) $(id).disabled = false; }
};
$("clear").onclick = () => {
  for (const key of ["original","candidate"]) {
    $(key).value = ""; $(key + "Name").textContent = "Файл не вибрано";
  }
  resetResults(); status("Виберіть один або два файли (до 5 МіБ кожен).");
};
