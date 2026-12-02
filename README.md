# P32. Alea-BFT: асинхронная репликация с византийскими отказами

**Проектное задание:** [Alea-BFT](https://distsys.ru/osukhoroslov/nis2/src/branch/main/project-tasks/p32-alea-bft.md)

**Участники:**

- Дегтярев Филипп
- Артем Коновалов
- Эйбатов Эмиль

## Запуск КТ-2

Из корня репозитория с запущенным Docker выполните две команды. Для каждого нового прогона укажите свободное имя каталога в `--out`.

```bash
bash src/build.sh
python3 src/run_checkpoint2.py --input src/workload/40.csv --out runs/kt2-01
```

Стенд запускает четыре реплики и одного клиента, отправляет 40 запросов и затем сам вызывает валидатор. Клиент считает запрос подтверждённым, когда получает ответы от двух разных реплик. В выходном каталоге `client-events.csv` содержит время отправок и ответов, `client-latency.csv` — задержку каждого запроса, а `validation.md` — результат сверки четырёх журналов доставки. Для короткой проверки можно передать `--input src/workload/one.csv`.

В записанном прогоне клиент подтвердил 40 запросов из 40. Медианная задержка составила 30,703 мс, порядок доставки совпал у всех четырёх реплик. [Посмотреть демонстрацию](https://disk.yandex.ru/i/vBCfSL0qr9ICYA) · [Открыть журналы прогона](nis/artifacts/demo-20261202-225705-618797/)

Чтобы повторить проверку данных с видео, достаточно Python 3:

```bash
python3 src/analysis/validate.py nis/artifacts/demo-20261202-225705-618797
```

## Навигация

- [Описание проекта](nis/project.md)
- [План эксперимента](nis/experiment-plan.md)
- [Контрольная точка 1](nis/checkpoints/01.md)
- [Контрольная точка 2](nis/checkpoints/02.md)
- [Контрольная точка 3](nis/checkpoints/03.md)
- [Состояние проекта](nis/status.md)
- [Стенд](src/run_checkpoint2.py) и [клиент](src/workload/client.py)
- [Валидатор](src/analysis/validate.py) и [проверки на испорченных журналах](src/analysis/test_delivery.py)
- [Таблица задержек](nis/artifacts/demo-20261202-225705-618797/client-latency.csv) и [результат проверки порядка](nis/artifacts/demo-20261202-225705-618797/validation.md)
