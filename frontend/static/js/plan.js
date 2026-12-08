// Stran Plan: prazne vrstice vaj odkriva »+ Dodaj vajo«; izbira treninga je skrita pri statusu »izpuščen«.
// Brez JS stran deluje: vse vrstice in izbire so vidne, strežnik pri »izpuščen« povezavo počisti.
(function () {
  const vrstice = [...document.querySelectorAll("#vaje-plana tr.vaja-plana")];
  const gumb = document.getElementById("dodaj-vajo");
  const polna = (tr) => [...tr.querySelectorAll("select, input")].some((p) => p.value);
  // vidne ostanejo vse izpolnjene vrstice in ena prazna za njimi, najmanj dve
  const vidnih = Math.max(vrstice.map(polna).lastIndexOf(true) + 2, 2);
  if (gumb && vrstice.length > vidnih) {
    vrstice.slice(vidnih).forEach((tr) => (tr.hidden = true));
    gumb.hidden = false;
    gumb.addEventListener("click", () => {
      const skrita = vrstice.find((tr) => tr.hidden);
      if (skrita) skrita.hidden = false;
      gumb.hidden = !vrstice.some((tr) => tr.hidden);
    });
  }

  document.querySelectorAll("form.status-plana").forEach((obrazec) => {
    const status = obrazec.querySelector('select[name="status"]');
    const izbira = obrazec.querySelector(".izbira-treninga");
    if (!status || !izbira) return;
    const osvezi = () => (izbira.hidden = status.value === "IZPUSCEN");
    status.addEventListener("change", osvezi);
    osvezi();
  });
})();
