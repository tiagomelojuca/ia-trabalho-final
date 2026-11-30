# Trabalho Final de Inteligência Artificial

*Do problema ao modelo, com dados próprios*

|                    |                                                              |
| ------------------ | ------------------------------------------------------------ |
| Curso              | Graduação em Computação - Universidade Federal do Ceará (UFC) |
| Disciplina         | Inteligência Artificial                                      |
| Equipes            | Grupos de 5 pessoas                                          |
| Data de entrega    | 11/12/2026                                                   |
| Formato da entrega | Vídeo (explicação, dataset, código e resultados)             |

## 1. Objetivo

Cada grupo deve escolher uma aplicação real de aprendizado de máquina, **construir o próprio dataset** e treinar um modelo para resolvê-la. O foco é percorrer o ciclo completo de um projeto de ML: definir o problema, coletar e rotular os dados, treinar e avaliar modelos e analisar criticamente os resultados, incluindo os erros.

## 2. Requisitos do trabalho

- **Dataset próprio:** a aplicação escolhida **não pode ter dataset público**. Antes de fechar o tema, o grupo deve verificar que não existe base equivalente no Kaggle, Hugging Face, UCI ou similares.
- **Arquiteturas permitidas:** redes MLP, redes convolucionais (CNN) e, para texto, mecanismos de atenção ou Transformers (incluindo fine-tuning de modelos pré-treinados).
- **Tamanho mínimo sugerido:** cerca de 300 a 500 imagens por classe (CNN); 1.000 ou mais textos (NLP); 1.000 ou mais amostras (MLP tabular ou de sensores). Transfer learning e data augmentation são permitidos.
- **Divisão dos dados:** separar treino, validação e teste evitando vazamento (por exemplo, por pessoa, local ou data, e não apenas aleatoriamente).
- **Ética e privacidade:** não usar rostos identificáveis nem dados pessoais sem consentimento, respeitando a LGPD.

## 3. Exemplos de aplicações

| Tipo | Exemplos de aplicações (dataset construído pelo grupo) |
| ---- | ------------------------------------------------------ |
| CNN (imagens) | Maturação de frutas regionais; doenças ou pragas em folhas; espécies de peixes ou aves do litoral; triagem de resíduos recicláveis; estado de conservação de calçadas; pratos da culinária regional; condição do mar a partir de fotos. |
| MLP (tabular / sensores) | Reconhecimento de atividade física com acelerômetro do celular; consumo de energia ou água; qualidade de água ou solo com sensores baratos (Arduino/ESP32); previsão de ocupação de salas ou do restaurante universitário; classificação de gestos. |
| Atenção / Transformers (texto) | Classificação de mensagens ou e-mails acadêmicos; sentimento em avaliações de locais; classificação de chamados de TI; detecção de golpes e fake news em português; intenção para chatbot universitário; classificação de trechos de editais. |

Os exemplos são apenas sugestões; os grupos podem propor outras aplicações, desde que atendam aos requisitos da seção 2 e sejam validadas pelo professor.

## 4. Entrega: vídeo de apresentação

O trabalho será entregue exclusivamente na forma de **um vídeo** (**duração máxima: 10 minutos**), com participação de todos os integrantes. O vídeo deve conter, nesta ordem:

| Parte | Conteúdo esperado |
| ----- | ----------------- |
| 1. Explicação do problema | Qual é a aplicação, por que ela é relevante, quem se beneficiaria e por que não existe dataset público. Definição da tarefa (classificação, regressão etc.) e das métricas de sucesso. |
| 2. Construção do dataset | Como os dados foram coletados (fontes, equipamentos, período), como foram rotulados e por quem, quantidade de amostras por classe, desafios encontrados (desbalanceamento, ruído, qualidade), pré-processamento, divisão treino/validação/teste e cuidados éticos. |
| 3. Aplicação do modelo, com código | Exibição e explicação do código em execução: arquitetura escolhida e justificativa, hiperparâmetros e treinamento. |
| 4. Análise dos resultados | Métricas no conjunto de teste (acurácia, F1, matriz de confusão etc.), curvas de treinamento, análise de erros com exemplos, limitações e possíveis melhorias. |
| 5. Conclusão | Principais aprendizados, dificuldades e trabalhos futuros. Contribuição de cada integrante do grupo. |

- O código deve aparecer no vídeo (notebook ou scripts em execução), com a tela legível.
- Além do vídeo, o grupo deve informar o link do **repositório com o código** e do **dataset** (ou instruções para acessá-lo), para que o trabalho possa ser conferido.
- O vídeo pode ser enviado por link (YouTube não listado, Google Drive ou similar) com acesso liberado ao professor.

## 5. Critérios de avaliação

| Critério | Peso |
| -------- | ---: |
| Apresentação do problema e relevância da aplicação | 10% |
| Qualidade e documentação do dataset (coleta, rotulagem, divisão, ética) | 25% |
| Modelo e implementação (código, arquitetura, treinamento) | 25% |
| Análise dos resultados (métricas, análise de erros, discussão crítica) | 25% |
| Clareza do vídeo e participação de todos os integrantes | 15% |

## 6. Prazos

| Etapa | Data |
| ----- | ---- |
| Definição do grupo e do tema (sugestão) | A combinar com o professor |
| **Entrega do vídeo, link do código e do dataset** | **11/12/2026** |

> Dica: comece pela coleta de dados, que costuma ser a etapa mais demorada. Um modelo simples com um bom dataset rende mais que um modelo sofisticado com dados fracos.
