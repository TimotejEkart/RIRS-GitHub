import { beforeEach, describe, expect, it, vi } from "vitest";

// vaja: [vaja, serije, ponovitve], prazen niz = prazno polje
function vrstica([vaja, serije, ponovitve] = ["", "", ""]) {
  const izbrana = vaja ? " selected" : "";
  return `<tr class="vaja-plana">
    <td><select name="vaje-0-vaja"><option value=""></option><option value="1"${izbrana}>Počep</option></select></td>
    <td><input type="number" name="vaje-0-st_serij" value="${serije}"></td>
    <td><input type="number" name="vaje-0-st_ponovitev" value="${ponovitve}"></td>
  </tr>`;
}

function obrazecStatusa(status) {
  return `<form class="status-plana">
    <select name="status">
      <option value="OPRAVLJEN"${status === "OPRAVLJEN" ? " selected" : ""}>opravljen</option>
      <option value="IZPUSCEN"${status === "IZPUSCEN" ? " selected" : ""}>izpuščen</option>
    </select>
    <span class="izbira-treninga"><select name="trening"><option value="">– brez povezave –</option></select></span>
  </form>`;
}

function stran({ vaje = [], praznih = 0, statusi = [], gumb = true } = {}) {
  const vrstice = [...vaje.map(vrstica), ...Array.from({ length: praznih }, () => vrstica())].join("");
  document.body.innerHTML = `
    ${statusi.map(obrazecStatusa).join("")}
    <table><tbody id="vaje-plana">${vrstice}</tbody></table>
    ${gumb ? '<button type="button" id="dodaj-vajo" hidden></button>' : ""}`;
}

async function zazeni() {
  vi.resetModules();
  await import("../static/js/plan.js");
}

const vidneVaje = () => [...document.querySelectorAll("#vaje-plana tr.vaja-plana")].filter((e) => !e.hidden).length;
const gumbDodaj = () => document.getElementById("dodaj-vajo");
const izbireTreninga = () => [...document.querySelectorAll(".izbira-treninga")];

function izberiStatus(obrazec, vrednost) {
  const select = obrazec.querySelector('select[name="status"]');
  select.value = vrednost;
  select.dispatchEvent(new Event("change"));
}

describe("vaje v obrazcu »Dodaj planiran trening«", () => {
  beforeEach(() => (document.body.innerHTML = ""));

  it("pri praznem obrazcu pokaže dve vrstici in gumb za dodajanje", async () => {
    stran({ praznih: 7 });
    await zazeni();
    expect(vidneVaje()).toBe(2);
    expect(gumbDodaj().hidden).toBe(false);
  });

  it("vsak klik doda eno vrstico, ko so vidne vse, gumb izgine", async () => {
    stran({ praznih: 4 });
    await zazeni();
    gumbDodaj().click();
    expect(vidneVaje()).toBe(3);
    expect(gumbDodaj().hidden).toBe(false);
    gumbDodaj().click();
    expect(vidneVaje()).toBe(4);
    expect(gumbDodaj().hidden).toBe(true);
  });

  it("izpolnjene vrstice ostanejo vidne in za njimi ena prazna", async () => {
    // npr. po neveljavnem vnosu, ko strežnik vrne obrazec z vpisanimi vajami
    stran({ vaje: [["1", "4", "8"], ["", "", ""], ["", "3", ""]], praznih: 4 });
    await zazeni();
    expect(vidneVaje()).toBe(4);
  });

  it("pri dveh ali manj vrsticah gumba ne pokaže", async () => {
    stran({ praznih: 2 });
    await zazeni();
    expect(vidneVaje()).toBe(2);
    expect(gumbDodaj().hidden).toBe(true);
  });

  it("brez gumba ne skrije nobene vrstice", async () => {
    stran({ praznih: 7, gumb: false });
    await zazeni();
    expect(vidneVaje()).toBe(7);
  });
});

describe("status planiranega treninga", () => {
  beforeEach(() => (document.body.innerHTML = ""));

  it("izbira treninga je skrita pri statusu izpuščen in vidna pri opravljen", async () => {
    stran({ statusi: ["OPRAVLJEN", "IZPUSCEN"] });
    await zazeni();
    expect(izbireTreninga().map((e) => e.hidden)).toEqual([false, true]);
  });

  it("ob menjavi statusa se izbira treninga skrije ali pokaže", async () => {
    stran({ statusi: ["OPRAVLJEN"] });
    await zazeni();
    const obrazec = document.querySelector("form.status-plana");
    izberiStatus(obrazec, "IZPUSCEN");
    expect(izbireTreninga()[0].hidden).toBe(true);
    izberiStatus(obrazec, "OPRAVLJEN");
    expect(izbireTreninga()[0].hidden).toBe(false);
  });
});
