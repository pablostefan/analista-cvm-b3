"""Subconjunto de texto do marco 5: chaves do gabarito e regra de seleção, sem rede e sem os textos reais."""
from avaliacao import gerar_texto


def test_chaves_sao_os_numeros_da_citacao_que_a_pergunta_nao_traz():
    assert gerar_texto.chaves("pagará R$ 2,00 por ação em 30/12/2026", "Quanto a empresa pagará em 2026?") == ["2,00", "30/12/2026"]


def test_sem_numero_vira_palavras_longas_fora_da_pergunta():
    c = gerar_texto.chaves("Trimestralmente, esta projeção será atualizada conforme câmbio", "Com que frequência a projeção muda?")
    assert c == ["trimestralmente", "atualizada", "conforme"]


def test_selecao_exclui_incompletas_e_e_deterministica(monkeypatch):
    rec = [{"id": f"rec-{i}", "split": "teste", "protocolo": f"P{i}", "ticker": "X", "pergunta": f"pergunta {i}", "citacao": f"texto {i}"}
           for i in range(1, 40)]
    monkeypatch.setattr(gerar_texto, "acertou_top3", lambda corpus, q: int(q["id"][4:]) % 3 != 0)
    a, b = gerar_texto.montar(rec, {}), gerar_texto.montar(rec, {})
    assert a == b and not {"txt-12", "txt-18"} & {i["id"] for i in a}
    assert sum(i["dificuldade"] == "irmaos_parecidos" for i in a) == len([i for i in range(1, 40) if i % 3 == 0 and i not in (12, 18)])
    assert sum(i["dificuldade"] == "busca_acerta" for i in a) == gerar_texto.ACERTOS
