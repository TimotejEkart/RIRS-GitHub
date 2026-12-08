---
name: nova-stran
description: Doda novo stran v Django aplikacijo (pogled, URL, predloga, povezava v meniju in testi). Uporabi, ko naloga zahteva nov zaslon, obrazec ali pregled podatkov za športnika, trenerja ali prehranskega svetovalca.
---

# Nova stran

Nova stran v KarRabimZaGym je vedno: funkcijski pogled + URL z imenom + predloga, ki deduje
`base.html` + testi. Pred začetkom preberi sprejemne kriterije zgodbe v
`docs/05-uporabniske-zgodbe.md` ali `docs/specs/NNN-*/spec.md` in wireframe v `docs/wireframes/`.

## Koraki

1. **Aplikacija.** Izberi obstoječo aplikacijo (`treningi`, `vnosi`, `dostop`, `uporabniki`).
   Novo aplikacijo ustvari samo, če to piše v `plan.md`.
2. **Model (če je potreben).** Polja slovensko, `__str__` obvezen (Ruff pravilo DJ008),
   `related_name` slovensko. Nato `python manage.py makemigrations <aplikacija>` in pokaži
   migracijo uporabniku. Obstoječih migracij ne spreminjaj.
3. **Obrazec.** `forms.py` v isti aplikaciji; omejitve (`min_value`, `max_length`) v obrazcu,
   ne v pogledu.
4. **Pogled** v `views.py`:
   ```python
   @login_required
   def plan_treningov(request):
       """Ena vrstica: kaj stran pokaže in kdo jo uporablja."""
       form = PlanForm(request.POST or None)
       if request.method == "POST" and form.is_valid():
           ...
           return redirect("plan_treningov")
       return render(request, "treningi/plan_treningov.html", {"form": form})
   ```
   - Samo POST akcije: `@require_POST` in po uspehu `redirect` (PRG vzorec).
   - Tuj objekt vedno filtriraj po lastniku: `get_object_or_404(Model, pk=pk, uporabnik=request.user)`.
   - Stran za strokovnjaka (trener/svetovalec): preveri `dostop.pravice.vidni_podatki(request.user, sportnik)`;
     če ključa ni, `raise Http404`. Če je `sportnik == request.user`, preusmeri na lastno stran.
5. **URL** v `<aplikacija>/urls.py`: `path("plan/", views.plan_treningov, name="plan_treningov")`.
   Ime URL-ja = ime pogleda.
6. **Predloga** `frontend/templates/<aplikacija>/<ime>.html`:
   ```django
   {% extends "base.html" %}
   {% block naslov %}Plan treningov{% endblock %}
   {% block meni %}treningi{% endblock %}
   {% block vsebina %}
   <h1>Plan treningov</h1>
   <form method="post">{% csrf_token %}{% include "_obrazec.html" %}<button type="submit">Shrani</button></form>
   {% endblock %}
   ```
   Povezave samo z `{% url %}`. JS, če je potreben, v `frontend/static/js/<ime>.js` (ne inline).
7. **Meni.** Če je stran glavna, dodaj `<li data-meni="...">` v `frontend/templates/base.html`.
8. **Testi.** Uporabi skill `pisanje-testov`: vsaj prijava obvezna, uspešen vnos, neveljaven
   vnos se ne shrani, tuj uporabnik nima dostopa (404).

## Preverjanje

Iz `backend`: `ruff check .` in `python manage.py test`; iz `frontend`: `npm run lint` in `npm test`.
Stran ročno odpri z `python manage.py runserver` (ali preveri podatke prek MCP `postgres`).
