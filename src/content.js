// All copy and figures come from the group report (National Foods, 2026). Shan is the only named rival.
// Each stop is one clicker step. `theme` sets background and text colour for the chapter.

const RED = ['#8e1b14', '#fff3e4']
const NAVY = ['#16233b', '#f3eee6']
const GREY = ['#5f5a55', '#ece8e2']
const GREEN = ['#103a31', '#effcf6']
const MINT = ['#7ed6b6', '#0f2f28']
const SAND = ['#efe2cc', '#33200f']
const PLUM = ['#2b1a2c', '#fbeee6']

export const CHAPTERS = [
  { title: 'Introduction', theme: RED, backdrop: 'heritage', stops: [
    { id: 'hero', layout: 'hero', h: 'From loved to innovative', p: "How National Foods used Drizz'l to win over young Pakistan." },
  ] },
  { title: 'History', theme: RED, backdrop: 'heritage', stops: [
    { id: 'hist-1', h: 'Born in Karachi, 1970', p: 'Waqar Hasan and Abdul Majeed set up National to fix a lack of good-quality spices. Salt and branded spices came first, then recipe mixes, pickles, ketchup and jams.' },
    { id: 'hist-2', h: 'Fifty years of growing up', list: ['1988: became a public limited company', '2012: opened a Dubai branch', '2017: took 60% of A-1 Bags and Supplies, Canada', '2025: sold most of A-1, keeping 9.5%'], p: 'Today owned by ATC Holdings.' },
  ] },
  { title: 'Building the brand', theme: RED, backdrop: 'heritage', stops: [
    { id: 'brand-1', h: 'One name, carried everywhere', p: "Every pack carries the National name, so trust in one product passes to the next. Drizz'l sits underneath as a sub-brand.", facts: [['~250', 'products'], ['13', 'categories']] },
    { id: 'brand-2', h: 'Why families choose National over Shan', p: 'Shan is its main rival in recipe mixes. National holds its ground through range, availability and familiarity.', facts: [['~60%', 'share in key categories (manager estimate)'], ['#1', 'in recipe mixes, its core range']] },
  ] },
  { title: 'The product family', theme: RED, backdrop: 'heritage', stops: [
    { id: 'family-1', h: 'A pantry in every home', facts: [['PKR 12bn+', 'ketchup sales, volume up 15%'], ['+45%', 'mayonnaise volume, sales above PKR 1bn'], ['9', 'new recipe mixes in FY2026']] },
    { id: 'family-2', h: 'A record year for new products', p: '25 new products launched in FY2026, across recipe mixes, sauces, pickles and desserts.', facts: [['25', 'launches in FY2026'], ['13', 'categories']] },
  ] },
  { title: 'Scale and reach', theme: NAVY, backdrop: 'reach', stops: [
    { id: 'reach-1', h: 'From three factories to 40+ countries', facts: [['PKR 49.9bn', 'standalone sales, FY2026, up 12%'], ['3', 'factories: Port Qasim, Nooriabad, Faisalabad'], ['40+', 'export countries']] },
    { id: 'reach-2', h: 'Still a Pakistan story', p: 'Exports fell to PKR 4.2bn from PKR 5.2bn.', facts: [['94.4%', 'of gross revenue is Pakistan'], ['23.1%', 'of exports go to the Middle East and KSA']] },
  ] },
  { title: 'The challenge', theme: GREY, backdrop: 'faded', stops: [
    { id: 'chal-1', h: 'Loved, but not seen as innovative', p: "National means family cooking. That heritage keeps selling, but it can feel dated to the next generation." },
    { id: 'chal-2', h: 'A country that got younger', p: 'Around 60% of Pakistanis were born after 1996. They reach for Sriracha, Peri Peri and BBQ, and imported brands have become costly.', question: 'How do you win them without losing family trust?' },
  ] },
  { title: 'How National researches', theme: GREEN, backdrop: 'research', stops: [
    { id: 'res-1', h: 'Where the data comes from', list: ['Consumer and Market Intelligence team', 'Household panel and retail audits', 'Brand-equity research by Foresight', 'Community and WhatsApp insights'], p: 'Staff track distribution, penetration, usage and margins.' },
    { id: 'res-2', h: 'Being named first', p: 'A five-year innovation pipeline is fed by research and trends. A Gen Z study pointed to convenience. Top-of-mind recall matters because general trade is about 80% of the market.' },
  ] },
  { title: 'Testing a new product', theme: GREEN, backdrop: 'research', stops: [
    { id: 'test-1', h: 'Asking before launching', p: "Firefly Analytica studied consumer demand for global sauces. Consumer testing included blind tastings." },
    { id: 'test-2', h: 'Tested locally', p: 'A Karachi recipe was consumer-tested, and one advertising concept was dropped for cultural reasons.' },
  ] },
  { title: "Drizz'l is born", theme: GREEN, backdrop: 'drizzl', stops: [
    { id: 'born-1', slow: true, h: 'Not your basic sauce', p: "National's first new category since 2017: a Gen Z sub-brand that borrows the parent's trust." },
    { id: 'born-2', layout: 'flavours', p: 'Launched with American BBQ, American Hot, Peri Peri, Thai Sriracha and Italian Red. Sweet Thai Chilli, Burger Sauce and Peri Peri Hot followed.' },
  ] },
  { title: 'The launch', theme: MINT, backdrop: 'drizzl', stops: [
    { id: 'launch-1', h: 'Made for dipping', p: 'Aimed at innovative Gen Z buyers in the premium and mid-mainstream markets. The name says drizzle and dip, the pack is distinctive, and the National name adds trust.', facts: [['3', 'launch cities: Karachi, Lahore, Islamabad']] },
    { id: 'launch-2', h: 'Loud, digital and out of home', p: "The \"Not your basic sauce\" campaign ran online and outdoors, with food festivals like Karachi Eat and tastings, created with IAL Saatchi & Saatchi." },
  ] },
  { title: 'In the market', theme: MINT, backdrop: 'drizzl', stops: [
    { id: 'mkt-1', h: 'A million tastes', facts: [['1M+', 'product trials in FY2026'], ['5', 'universities with student ambassadors']], p: 'Cinema branding, FIFA World Cup streaming and new BBQ and Red Italian pouches followed in 2026.' },
    { id: 'mkt-2', h: 'Tried once, bought again?', list: ['Competition for shelf space', 'A premium price is harder to justify during inflation', 'People sample at events but may not re-purchase', 'No published data on Drizz\'l sales or re-purchase'] },
  ] },
  { title: 'Vision and targeting', theme: SAND, backdrop: 'strategy', stops: [
    { id: 'vis-1', h: 'Food that enriches lives everywhere', list: ['Wider retail availability', 'Growing modern trade', 'Investing in facilities and quality', 'Innovation', 'International expansion'] },
    { id: 'vis-2', h: 'Two brands, two audiences', rows: [['', 'National core', "Drizz'l"], ['Who', 'Middle and mass groups', 'Younger, higher-income Gen Z'], ['Where', 'Nationwide, rural and export', 'Karachi, Lahore, Islamabad'], ['Values', 'Reliability and familiarity', 'Global flavours'], ['Use', 'Everyday and special cooking', 'Dipping, marinating, snacking']] },
  ] },
  { title: 'Positioning', theme: SAND, backdrop: 'strategy', stops: [
    { id: 'pos-1', h: 'Where each brand stands', p: 'National: reliable in home cooking. Drizz\'l: bold flavours from a trusted local company. Shan: National\'s main rival in recipe mixes.' },
  ] },
  { title: 'Growth', theme: SAND, backdrop: 'strategy', stops: [
    { id: 'grow-1', h: 'Growth from volume, not just price', facts: [['~PKR 8bn', 'local revenue growth, FY2026'], ['62%', 'came from volume'], ['101k', 'shops covered, up from 75k in FY22']] },
    { id: 'grow-2', h: 'Four ways to grow', p: 'Growth comes from both existing and new offers.' },
  ] },
  { title: 'Competitors', theme: SAND, backdrop: 'strategy', stops: [
    { id: 'comp-1', h: 'Where National stands', p: 'Strengths, weaknesses, opportunities and threats from the reports and the interview.' },
    { id: 'comp-2', h: 'Shan, and the fight for the shelf', p: 'Brand-switching is common, so taste, packaging and quality decide. Core brands win on range, availability and familiarity. Drizz\'l should win on flavour, new uses and youth relevance, not price.' },
  ] },
  { title: 'Product', theme: PLUM, backdrop: 'sevenps', group: '7Ps', stops: [
    { id: 'p-product', h: 'Product', p: 'Staples plus convenience: refillable pickle pouches, a 180g crushed-pickle trial pack, a Trifle Pack that saves about PKR 80, crunch oils, and new Drizz\'l flavours. More choice also means harder planning and stock control.' },
  ] },
  { title: 'Price', theme: PLUM, backdrop: 'sevenps', group: '7Ps', stops: [
    { id: 'p-price', h: 'Price', facts: [['PKR 171', "per 100g, Drizz'l Peri Peri (PKR 480, 280g)"], ['~5%', 'above a comparable local peri peri sauce'], ['38% to 35%', 'gross margin, Jul–Sep 2025 to 2026']], p: 'A premium has to be earned by quality and image, and rising costs limit discounting.' },
  ] },
  { title: 'Place', theme: PLUM, backdrop: 'sevenps', group: '7Ps', stops: [
    { id: 'p-place-1', h: 'Place', facts: [['350+', 'distributors'], ['1,097', 'order bookers'], ['605', 'modern retail locations']], p: 'Factories in Port Qasim, Nooriabad and Faisalabad. Drizz\'l launched in Karachi, Lahore and Islamabad.' },
    { id: 'p-place-2', h: 'Reaching every corner', facts: [['54', 'towns in the rural programme'], ['5,119', 'rural locations, 21% growth'], ['~80%', 'of the market is general trade']], p: 'Also online through Krave Mart, pandamart and Daraz, and through Food Services to restaurants.' },
  ] },
  { title: 'Promotion', theme: PLUM, backdrop: 'sevenps', group: '7Ps', stops: [
    { id: 'p-promo-1', h: 'Promotion', rows: [['Campaign', 'Result'], ['Aaj Kya Pakega (recipe mixes)', 'Silver Effie'], ['Switch It Up (mayo)', '184M ad impressions'], ["Campus Crew (Drizz'l)", '1M+ trials'], ['Trifle Pack content', 'PKR 30M+ extra revenue'], ['Made Easy recipes', '~24M people reached']] },
    { id: 'p-promo-2', h: 'Reach is not loyalty', facts: [['PKR 3.7bn', 'advertising and promotion, flat year on year'], ['40%', 'of selling and distribution costs']], p: 'Impressions and samples do not prove re-purchase. NFL is now re-investing in TV.' },
  ] },
  { title: 'People', theme: PLUM, backdrop: 'sevenps', group: '7Ps', stops: [
    { id: 'p-people', h: 'People', facts: [['936', 'employees in FY2026'], ['1,097', 'order bookers in the field']], p: 'Order bookers, food-service staff and campus ambassadors shape how customers meet the brand. Training them in food pairing would back Drizz\'l.' },
  ] },
  { title: 'Process', theme: PLUM, backdrop: 'sevenps', group: '7Ps', stops: [
    { id: 'p-process', h: 'Process', list: ['Integrated and AI-enabled business planning', 'Mobile tools to monitor field work', 'X-ray checks and precise weighing for quality', 'Community and WhatsApp for customer insight'] },
  ] },
  { title: 'Physical evidence', theme: PLUM, backdrop: 'sevenps', group: '7Ps', stops: [
    { id: 'p-evidence', h: 'Physical evidence', p: 'Halal, BRCGS, FSSC 22000 and ISO accreditations, an accredited Port Qasim lab, refreshed recipe-mix packs and distinctive Drizz\'l packaging.' },
  ] },
  { title: 'Our solution', theme: MINT, backdrop: 'drizzl', stops: [
    { id: 'sol-1', h: 'What needs fixing', list: ['National is tied to traditional cooking', 'Sampling builds trial, not re-purchase', 'The premium price makes a first full bottle a risk', "No proof yet that Drizz'l lifts National's image"] },
    { id: 'sol-2', h: 'Three options, one choice', p: 'Option C builds re-purchase in one city first. It is slower, but gives evidence before spending nationally.' },
  ] },
  { title: 'The journey', theme: MINT, backdrop: 'drizzl', stops: [
    { id: 'journey', h: 'Sample to re-purchase', list: ['Notice: campus, creators and food events', 'Try: a costed trial pouch and guided sampling', 'Repeat: a limited coupon, nearby outlets, recipes', 'Believe: "Give desi food a global twist"'] },
  ] },
  { title: 'The Lahore pilot', theme: SAND, backdrop: 'lahore', stops: [
    { id: 'pilot-1', h: 'Lahore first, 2027', p: 'For 18 to 25 year-old students and young professionals, with 50 roll, burger and shawarma outlets near campuses and a matched control area.' },
    { id: 'pilot-2', h: 'What success looks like', facts: [['30%', 're-purchase within 90 days'], ['+8 pts', 'innovation rating among 18–25s'], ['50', 'Lahore outlets activated'], ['Month 9', 'trial packs reach positive margin']] },
  ] },
  { title: 'Plan and budget', theme: GREEN, backdrop: 'research', stops: [
    { id: 'plan-1', h: 'Four quarters, four decisions', p: 'Each phase ends with a go or no-go gate. Rawalpindi and Faisalabad follow in 2028 only if Lahore hits its targets.' },
    { id: 'plan-2', h: 'Where the money goes', list: ['30% outlet partnerships and sampling', '25% digital content and creators', '20% trial packs and repeat coupons', '15% trade and shelf visibility', '10% research and measurement'], p: 'Led by a brand manager. No TV: digital, retail and events reach this audience better.' },
  ] },
  { title: 'Risks and the close', theme: RED, backdrop: 'heritage', stops: [
    { id: 'close-1', h: 'What could go wrong, and what National gains', rows: [['Risk', 'Response'], ['Low re-purchase', 'Research flavour, price and use first'], ['Pack costs rise', 'Fewer variants, re-cost packs'], ['Slow stock', 'Small orders, quick redistribution']], p: "If it works, National earns proof that it can be loved and innovative at once." },
    { id: 'close-2', layout: 'close', h: 'Give desi food a global twist', p: 'Marketing group project for Mr. Imran, 2026' },
  ] },
]

export const GROUP = ['Aleena Khanum', 'Fatima Shahzad', 'Hira Iftikhar', 'Ahmed Gul', 'Muhammad Owais']

export const STOPS = CHAPTERS.flatMap((c, ci) => c.stops.map((s) => ({ ...s, chapter: ci, theme: s.theme ?? c.theme })))
export const N = STOPS.length
const INDEX = Object.fromEntries(STOPS.map((s, i) => [s.id, i]))
export const at = (id) => {
  if (!(id in INDEX)) throw new Error(`Unknown stop ${id}`)
  return INDEX[id]
}

export const FLAVOURS = [
  { key: 'peri-peri', name: 'Portuguese Peri Peri', taste: 'Medium spicy and tangy', sauce: '#e86d16', bg: '#7ed6b6', ink: '#0f2f28' },
  { key: 'american-hot', name: 'American Hot', taste: 'Hot and spicy', sauce: '#da3510', bg: '#2a1a12', ink: '#ffe2c4' },
  { key: 'thai-sweet-chilli', name: 'Thai Sweet Chilli', taste: 'Sweet and spicy', sauce: '#a23e21', bg: '#4a2d6e', ink: '#f4eaff' },
  { key: 'american-bbq', name: 'American BBQ', taste: 'Sweet and smoky', sauce: '#52270f', bg: '#22305a', ink: '#fff1dc' },
]
