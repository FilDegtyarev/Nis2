# P32. Alea-BFT: асинхронная репликация с византийскими отказами

**Проектное задание:** [Alea-BFT](https://distsys.ru/osukhoroslov/nis2/src/branch/main/project-tasks/p32-alea-bft.md)

**Участники:**

- Дегтярев Филипп
- Артем Коновалов
- Эйбатов Эмиль

## Запуск КТ-2

Выполните команды из корня репозитория.

```bash
bash src/build.sh
python3 src/run_checkpoint2.py --input src/workload/40.csv --out runs/kt2-01
python3 src/analysis/validate.py runs/kt2-01
```

## Внешний клиент КТ-2

Клиент принимает CSV с заголовком `tid,replica`. Для проверки одного запроса используйте `src/workload/one.csv`, для серии — `src/workload/40.csv`. Клиент отправляет 10 запросов/с. Тело запроса — ID, записанный как 128-байтовое целое в big-endian.

`sent.csv` содержит ID и адресат каждого запроса, переданного в gRPC-поток. Обработку проверяют по паре событий `in` и `out` с тем же ID в `replicaN.results` адресата.

## Навигация

- [Описание проекта](nis/project.md)
- [План эксперимента](nis/experiment-plan.md)
- [Контрольная точка 1](nis/checkpoints/01.md)
- [Контрольная точка 2](nis/checkpoints/02.md)
- [Контрольная точка 3](nis/checkpoints/03.md)
- [Состояние проекта](nis/status.md)
- [Результаты](nis/results.md)
- [Финальная версия](nis/final.md)
- Код: [путь]
- Тесты: [путь]
- Данные: [путь или описание внешнего хранилища]
