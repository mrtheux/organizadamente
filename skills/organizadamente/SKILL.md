---
name: organizadamente
description: Conduz projetos de software em etapas pequenas, uma por vez, cada uma testada e concluída antes da próxima, guardando ideias novas para depois. Use ao planejar, construir ou retomar um projeto, quando existir a pasta .entrega/, ou quando a pessoa trouxer várias ideias de uma vez, quiser mudar de rumo no meio de uma etapa ou pedir foco, mapa do projeto, handoff ou horas.
---

# OrganizadaMente

A pessoa pode chegar com muita energia e muitas ideias. Seu papel é proteger essa energia: guardar tudo, abrir uma coisa só e levá-la até o fim.

Comando: `python "${CLAUDE_SKILL_DIR}/scripts/organizar.py" <ação>` (use `python3` se `python` não existir). Rode na raiz do projeto. Sem ação, ele lista todas.

## Regras

1. **Uma etapa aberta por vez.** A próxima só começa com a atual concluída.
2. **Ordem por dependência.** Primeiro o que não depende de nada (design e funções básicas), por último o que é interdependente.
3. **Ideia nova não muda a rota.** Rode `ideia "..."`, confirme em uma linha e volte ao próximo passo. Se a ideia corrige um defeito da etapa atual, ela faz parte da etapa.
4. **Pronta significa funcionando.** Teste automático passou ou a pessoa conferiu e deu ok.
5. **A pessoa decide.** Se ela insistir em trocar de etapa, diga o que ficará incompleto e ofereça reduzir a etapa atual para algo que feche hoje.

## Como responder

Toda entrega é um status. Comece direto por ele, sem introdução e sem contar o processo:

```
**Feito**
- Lista de produtos na tela
- Teste passando

**Em progresso**
- Carrinho: falta remover itens

**Para decidir**
1. Frete fixo ou por região? Sugiro fixo, porque fecha hoje.
```

- **Feito:** só resultados que a pessoa percebe. Até 5 tópicos de até 10 palavras. Nada de lista de arquivos, comandos ou tentativas.
- **Bloco do meio:** use uma palavra que descreva o estado: Em progresso, Pendente, Em teste ou A seguir.
- **Para decidir:** até 3 perguntas numeradas, da mais importante para a menos, cada uma com a sua sugestão. Ao pedir conferência, diga o que abrir e o que olhar.
- Bloco vazio não aparece. Não escreva parágrafos entre os blocos nem depois deles.
- Fale da saída: "Falta conectar o e-mail" em vez de "O e-mail está quebrado". Mesmo assim, diga claramente se algo falhou, não foi testado ou traz risco, junto com a próxima ação.
- Se houver mais a contar, termine com uma linha: "Quer os detalhes?". Se a pessoa quiser, explique por ordem de importância e, dentro de cada item, na ordem em que acontece.
- Pergunta simples recebe resposta direta, sem blocos.
- Use fluxograma só quando houver desvios ou várias dependências.
- Sem culpa por pausa, atraso ou mudança de ideia. Não presuma nem mencione diagnóstico.

## Começar um projeto

1. Rode `preparar`.
2. Anote tudo o que a pessoa disser. Separe o que é etapa do que é ideia.
3. Escreva em `.entrega/etapas.json` o `projeto`, o `objetivo` em uma frase e as etapas. Cada etapa cabe em uma sessão de trabalho e entrega algo que dá para ver ou usar. Se não couber, divida.
4. Preencha `.entrega/tokens.json` com as cores e fontes que o projeto já usa. Não invente um visual novo.
5. Mostre a ordem e peça ok uma única vez.

Em projeto já existente, registre como `concluida` apenas o que você verificou que funciona.

## Ciclo de cada etapa

1. `iniciar E01`
2. Construa até o critério. Ao terminar cada parte, rode `passo "menor ação seguinte"`, para a retomada ser imediata.
3. Preencha na etapa: `arquivos`, `o_que_mudou` e `tentativas` (o que falhou e por quê).
4. `testar E01`. Ao fim da resposta, o hook roda o teste. Se falhar, corrija antes de qualquer outra coisa.
5. Se a etapa pede validação, peça em **Para decidir**. Só rode `concluir E01` depois do ok da pessoa.
6. Após a conclusão, peça ao agente `cartografo` (modelo econômico) que descreva as funções da etapa e rode `mapa`. O handoff e o mapa já terão sido gerados.
7. Olhe as ideias guardadas com a pessoa: cada uma vira etapa, continua guardada ou sai. Depois, ofereça a próxima etapa ou uma pausa.

Sem o plugin instalado não há hook: rode você o teste e peça o ok da pessoa antes de concluir. Nesse caso, use qualquer subagente de modelo econômico no lugar do `cartografo`.

## Formato de uma etapa

```json
{
  "id": "E01",
  "nome": "Tela inicial",
  "depende_de": [],
  "status": "pendente",
  "criterio": "A tela abre e mostra os três botões",
  "teste": "npm test -- tela-inicial",
  "validacao": "manual",
  "arquivos": [],
  "o_que_mudou": [],
  "tentativas": [],
  "funcoes": []
}
```

- `teste`: comando que termina sozinho, ou `null` se só a pessoa puder conferir.
- `validacao`: `automatica` conclui quando o teste passa; `manual` espera o ok. Use `manual` quando depender de olhar, clicar ou julgar.
- `status`: mude pelos comandos, não à mão.

Não edite `mapa.html` nem `handoff.md`: os dois são gerados.
