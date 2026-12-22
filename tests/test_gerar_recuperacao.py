from avaliacao import gerar_recuperacao as g

DOCS = [{"protocolo": "P1", "ticker": "X3", "split": "teste"}]


def test_citacao_literal_entra_com_posicao_e_o_resto_e_contado(tmp_path):
    (tmp_path / "P1.txt").write_text("A companhia   aprovou\no pagamento de JCP.\nO pagamento de JCP será em março. Repete: casa casa.")
    rasc = [{"protocolo": "P1", "pergunta": " Quando? ", "citacao": "será em março"},
            {"protocolo": "P1", "pergunta": "x", "citacao": "texto que não existe"},
            {"protocolo": "P1", "pergunta": "y", "citacao": "pagamento de JCP"},          # aparece 2 vezes
            {"protocolo": "P1", "pergunta": "z", "citacao": "A companhia aprovou"},       # quebra de linha normalizada
            {"protocolo": "P9", "pergunta": "w", "citacao": "casa"},
            {"protocolo": "P1", "pergunta": "mesma", "citacao": "será em março"}]
    itens, rec = g.montar(DOCS, rasc, tmp_path)
    assert [i["pergunta"] for i in itens] == ["Quando?", "z"] and itens[0]["id"] == "rec-1"
    texto = g.texto_do_documento("P1", tmp_path)
    assert all(texto[i["inicio"]:i["fim"]] == i["citacao"] for i in itens) and itens[0]["split"] == "teste"
    assert rec == {"documento_fora_da_lista": 1, "citacao_nao_literal": 1, "citacao_repetida_no_documento": 1, "duplicada": 1}
