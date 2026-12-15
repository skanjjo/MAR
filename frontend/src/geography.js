import countries from './countries';

export const continents = [
  { name: 'Afrika', codes: 'AO DZ BJ BW BF BI CM CF TD CI CG CD DJ EG GQ ER ET GA GM GH GN GW KE LS LR LY MG ML MA MR MZ NA NE NG RW SN SL SO ZA SD SS SZ TZ TG TN UG EH ZM ZW' },
  { name: 'Antarktika', codes: 'AQ' },
  { name: 'Asya', codes: 'AF AM AZ BH BD BT KH CN CY GE HK IN ID IQ IR IL JP JO KZ KG KW LA LB MY MN MM NP OM PK PH QA SA SG KR LK SY TW TJ TH TR TM AE UZ VN YE' },
  { name: 'Avrupa', codes: 'AL AT BY BE BA BG HR CZ DK EE FI FR DE GR HU IE IT LT LU MK MD ME NL NO PL PT RO RU RS SK SI ES SE CH UA GB' },
  { name: 'Güney Amerika', codes: 'AR BO BR CL CO EC GF GY PY PE SR UY VE' },
  { name: 'Kuzey Amerika', codes: 'BB BZ CA CR CU DO SV GP GT HT HN JM MQ MX NI PA TT US' },
  { name: 'Okyanusya', codes: 'AU NZ PG' },
];

const continentByCode = new Map(continents.flatMap(({ name, codes }) =>
  codes.split(' ').map(code => [code, name]),
));

export const countryContinent = country => continentByCode.get(countries[country]) ?? '';
