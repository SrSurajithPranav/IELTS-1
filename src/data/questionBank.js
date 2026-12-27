import { normalizeTrainingBankData } from './questionBankUtils.js';

export { normalizeTrainingBankData };

export const GRAMMAR_QUESTIONS = [
  { id: 'G001', q: "Choose the correct passive: 'The project ___ by the team last week.'", opts: ['was completed', 'is completed', 'were completed', 'has completed'], c: 0, exp: "Past passive = was/were + past participle. 'Project' is singular.", diff: 'beginner', tag: 'passive-voice' },
  { id: 'G002', q: 'Which sentence uses a relative clause correctly?', opts: ['The student who passed was happy.', 'The student which passed was happy.', 'The student that he passed was happy.', 'The student, he passed, was happy.'], c: 0, exp: "Use 'who' for people.", diff: 'beginner', tag: 'relative-clauses' },
  { id: 'G003', q: "Select the correct conditional: 'If I ___ harder, I would have passed.'", opts: ['study', 'studied', 'had studied', 'have studied'], c: 2, exp: 'Third conditional uses past perfect.', diff: 'intermediate', tag: 'conditionals' },
  { id: 'G004', q: "Identify the error: 'The informations provided were useful.'", opts: ["'informations' -> 'information'", "'were' -> 'was'", "'provided' -> 'providing'", 'No error'], c: 0, exp: "'Information' is uncountable.", diff: 'beginner', tag: 'countable-uncountable' },
  { id: 'G005', q: "'Despite ___ the rain, the match continued.' - choose the correct form.", opts: ['of', 'despite', 'that', 'nothing'], c: 3, exp: "'Despite' is followed by a noun phrase.", diff: 'intermediate', tag: 'prepositions' },
  { id: 'G006', q: "Choose the correct article: '___ IELTS exam tests four key skills.'", opts: ['A', 'An', 'The', 'No article'], c: 2, exp: "'The IELTS exam' refers to a known exam.", diff: 'beginner', tag: 'articles' },
  { id: 'G007', q: 'Which phrase correctly shows contrast?', opts: ['Furthermore, the results improved.', 'Nevertheless, the results improved.', 'Similarly, the results improved.', 'Consequently, the results improved.'], c: 1, exp: "'Nevertheless' introduces contrast.", diff: 'intermediate', tag: 'linking-words' },
  { id: 'G008', q: 'She suggested ___ the library for revision.', opts: ['to visit', 'visiting', 'visit', 'visited'], c: 1, exp: "'Suggest' is followed by gerund.", diff: 'beginner', tag: 'gerunds-infinitives' },
  { id: 'G009', q: "Which is correct? 'The number of students ___ increasing.'", opts: ['are', 'were', 'is', 'have been'], c: 2, exp: "'The number of' is singular.", diff: 'intermediate', tag: 'subject-verb-agreement' },
  { id: 'G010', q: "Pick the correct comparative: 'This essay is ___ the previous one.'", opts: ['more better than', 'better than', 'more good than', 'gooder than'], c: 1, exp: "'Better' is already comparative.", diff: 'beginner', tag: 'comparatives' },
];

export const VOCAB_QUESTIONS = [
  { id: 'V001', q: "What does 'ubiquitous' mean?", opts: ['Extremely rare', 'Appearing everywhere', 'Highly dangerous', 'Difficult to understand'], c: 1, exp: "'Ubiquitous' means present everywhere.", diff: 'intermediate', tag: 'academic-vocab' },
  { id: 'V002', q: "'Make or do?' - '___ a mistake'", opts: ['Do', 'Make', 'Have', 'Take'], c: 1, exp: "'Make a mistake' is correct.", diff: 'beginner', tag: 'collocations' },
  { id: 'V003', q: "Which word best replaces 'important' for a higher IELTS band?", opts: ['Big', 'Crucial', 'Main', 'Good'], c: 1, exp: "'Crucial' is more precise/formal.", diff: 'beginner', tag: 'synonyms' },
  { id: 'V004', q: "What does 'mitigate' mean?", opts: ['To worsen something', 'To measure something', 'To lessen severity', 'To ignore a problem'], c: 2, exp: "'Mitigate' means reduce severity.", diff: 'intermediate', tag: 'academic-vocab' },
  { id: 'V005', q: "Which word means 'to make something significantly worse'?", opts: ['Alleviate', 'Exacerbate', 'Mitigate', 'Ameliorate'], c: 1, exp: "'Exacerbate' means worsen.", diff: 'intermediate', tag: 'academic-vocab' },
  { id: 'V006', q: "What is the noun form of 'analyse'?", opts: ['Analysing', 'Analysed', 'Analysis', 'Analyst'], c: 2, exp: "'Analysis' is the noun.", diff: 'beginner', tag: 'word-forms' },
  { id: 'V007', q: "Academic paraphrase of 'people think':", opts: ['Scholars argue', 'Guys believe', 'Folks reckon', 'Persons say'], c: 0, exp: "'Scholars argue' is formal.", diff: 'intermediate', tag: 'academic-register' },
  { id: 'V008', q: "'The policy had a ___ effect on employment.' - best fit:", opts: ['deleterious', 'nice', 'good', 'regular'], c: 0, exp: "'Deleterious' means harmful.", diff: 'advanced', tag: 'academic-vocab' },
  { id: 'V009', q: "Choose the correct collocation: '___ a decision'", opts: ['Do', 'Make', 'Have', 'Take'], c: 1, exp: "'Make a decision' is correct.", diff: 'beginner', tag: 'collocations' },
  { id: 'V010', q: "'The research ___ several unexpected patterns.' - best verb?", opts: ['showed', 'told', 'said', 'spoke'], c: 0, exp: "Research 'shows' or 'reveals'.", diff: 'beginner', tag: 'academic-verbs' },
];

export const READING_QUESTIONS = [
  { id: 'R001', q: 'In IELTS Reading, what is the difference between FALSE and NOT GIVEN?', opts: ['FALSE contradicts the passage; NOT GIVEN is not mentioned', 'Both mean the statement is wrong', 'NOT GIVEN means the author disagrees', 'FALSE means the answer is in another paragraph'], c: 0, exp: 'FALSE explicitly contradicts information in the text; NOT GIVEN means there is no evidence either way.', diff: 'beginner', tag: 'tfng' },
  { id: 'R002', q: '[Urban Heat Islands] Reflective cool pavements reduced peak surface temperatures by 6°C, while street-level tree canopies lowered air temperatures by 2.5°C. Which statement is TRUE?', opts: ['Tree canopies cooled surfaces by 6°C', 'Reflective pavements lowered peak surface temperatures by 6°C', 'Green roofs had no cooling effect', 'Only coastal cities benefited'], c: 1, exp: 'The passage states reflective cool pavements reduced peak surface temperatures by 6°C.', diff: 'intermediate', tag: 'true-false-ng' },
  { id: 'R003', q: 'When matching headings to paragraphs, what should you focus on first?', opts: ['The main idea of the whole paragraph', 'Individual numbers and dates', 'The last word of the paragraph', 'Proper nouns only'], c: 0, exp: 'Matching headings tests your ability to identify the central theme of each paragraph.', diff: 'intermediate', tag: 'matching-headings' },
  { id: 'R004', q: 'In summary completion with a word limit of NO MORE THAN TWO WORDS, which answer is invalid?', opts: ['stormwater retention', 'clean energy', 'renewable solar power', 'urban cooling'], c: 2, exp: '"renewable solar power" is three words and exceeds the two-word limit.', diff: 'beginner', tag: 'summary-completion' },
];

export const LISTENING_QUESTIONS = [
  { id: 'L001', q: '[Section 1 – Sports Centre] "Off-peak access runs from 6:30 a.m. until 4:00 p.m. and costs £38 per month, or £45 with the weekend sauna pass." How much is the standard off-peak membership?', opts: ['£38 per month', '£45 per month', '£7 per month', '£6.30 per month'], c: 0, exp: 'The standard off-peak membership is £38; £45 includes the optional £7 sauna pass (a common IELTS distractor).', diff: 'beginner', tag: 'section-1' },
  { id: 'L002', q: '[Section 2 – Botanical Tour] "Photography for personal use is welcome, but tripods are not permitted on the narrow boardwalks." What is prohibited?', opts: ['Personal cameras', 'Tripods', 'Guided tours', 'Taking notes'], c: 1, exp: 'Personal photography is allowed, while tripods are prohibited on the boardwalks.', diff: 'beginner', tag: 'section-2' },
  { id: 'L003', q: '[Section 3 – Fieldwork] "Three of the twelve sensors lost battery power during the frost, so we should exclude those readings." Why are three readings excluded?', opts: ['Calibration error', 'Frost-related battery failure', 'Flood damage', 'Missing spreadsheet'], c: 1, exp: 'The sensors lost battery power during the frost.', diff: 'intermediate', tag: 'section-3' },
  { id: 'L004', q: '[Section 4 – Marine Biology] "Along mid-ocean ridges, specialised bacteria perform chemosynthesis, converting sulphide compounds into organic nutrients." What process replaces photosynthesis?', opts: ['Evaporation', 'Chemosynthesis', 'Fermentation', 'Oxidation'], c: 1, exp: 'The lecturer explicitly identifies chemosynthesis.', diff: 'advanced', tag: 'section-4' },
];

export const WRITING_QUESTIONS = [
  { id: 'W001', q: 'In IELTS Academic Writing Task 1, what is essential for Band 7+ Task Achievement?', opts: ['Writing a personal opinion on the chart', 'Including a clear overview of main trends and key comparisons', 'Listing every single number in the table', 'Writing over 350 words'], c: 1, exp: 'An Academic Task 1 response requires a clear overview of main trends without personal opinion.', diff: 'intermediate', tag: 'task-1-academic' },
  { id: 'W002', q: 'In General Training Task 1, when writing to a company manager you do not know by name, which sign-off is appropriate?', opts: ['Cheers,', 'Yours faithfully,', 'Best wishes,', 'See you soon,'], c: 1, exp: 'Formal letters starting with "Dear Sir or Madam" end with "Yours faithfully,". ', diff: 'beginner', tag: 'task-1-gt' },
  { id: 'W003', q: 'In Task 2 "Discuss both views and give your opinion", what happens if you only discuss one side?', opts: ['Task Response score is capped', 'Only Grammar is affected', 'Word count is doubled', 'It automatically scores Band 7'], c: 0, exp: 'Failing to address all parts of the prompt limits Task Response.', diff: 'intermediate', tag: 'task-2' },
];

export const SPEAKING_QUESTIONS = [
  { id: 'S001', q: 'How long should you speak during IELTS Speaking Part 2 (Cue Card)?', opts: ['30 seconds', '1 to 2 minutes', '5 minutes', '10 seconds'], c: 1, exp: 'After 1 minute of preparation, you should speak for 1 to 2 minutes.', diff: 'beginner', tag: 'part-2' },
  { id: 'S002', q: 'In Speaking Part 3, what type of response does the examiner expect?', opts: ['One-word yes/no answers', 'Extended, analytical answers with reasons and examples', 'Memorised Part 1 scripts', 'Reading from the cue card'], c: 1, exp: 'Part 3 tests abstract discussion, justification, and comparison.', diff: 'intermediate', tag: 'part-3' },
  { id: 'S003', q: 'Which strategy best maintains Fluency and Coherence when you need thinking time?', opts: ['Stay silent for 15 seconds', 'Use natural discourse markers like "That is an interesting point..."', 'Repeat the question word-for-word three times', 'Switch topics completely'], c: 1, exp: 'Natural fillers and discourse markers keep speech fluent without awkward pauses.', diff: 'intermediate', tag: 'fluency' },
];

export const TEST_KNOWLEDGE_QUESTIONS = [
  { id: 'TK001', q: 'Which IELTS band score is typically required for UK university admission?', opts: ['5.0', '5.5', '6.0-6.5', '9.0'], c: 2, exp: 'Typical requirement is around 6.0-6.5 overall.', diff: 'beginner', tag: 'band-requirements' },
  { id: 'TK002', q: 'How long is the IELTS Academic Writing test?', opts: ['30 min', '60 min', '90 min', '2 hours'], c: 1, exp: 'Writing test duration is 60 minutes.', diff: 'beginner', tag: 'test-timing' },
  { id: 'TK003', q: 'How many sections in IELTS Listening?', opts: ['2', '3', '4', '5'], c: 2, exp: 'Listening has 4 sections.', diff: 'beginner', tag: 'test-structure' },
  { id: 'TK004', q: 'How many total questions in IELTS Academic Reading?', opts: ['30', '35', '40', '45'], c: 2, exp: 'Reading has 40 questions.', diff: 'beginner', tag: 'test-structure' },
  { id: 'TK005', q: 'Maximum band score per skill?', opts: ['7.0', '8.0', '9.0', '10.0'], c: 2, exp: 'Each skill is scored out of Band 9.', diff: 'beginner', tag: 'scoring' },
];

export const ADVANCED_QUESTIONS = [
  { id: 'A001', q: 'Which feature most distinguishes Band 7 from Band 8 in writing?', opts: ['Word count', 'Consistent control of complex grammar and sophisticated vocabulary', 'Number of paragraphs', 'Writing speed'], c: 1, exp: 'Band 8 requires sustained control and precision.', diff: 'advanced', tag: 'band-descriptors' },
  { id: 'A002', q: "What is 'hedging' in academic writing?", opts: ['Cautious language to avoid overclaiming', 'Very strong assertions', 'Repeating facts', 'Using short sentences only'], c: 0, exp: 'Hedging uses cautious claims like may/suggests.', diff: 'advanced', tag: 'hedging' },
  { id: 'A003', q: 'For a student stuck at Band 6, what often improves fastest?', opts: ['Target weak question types with drills', 'Study all skills equally always', 'Memorise Band 9 essays', 'Switch test type'], c: 0, exp: 'Targeted drilling has highest leverage.', diff: 'advanced', tag: 'study-strategy' },
  { id: 'A004', q: "What is 'lexical sophistication'?", opts: ['Longest words possible', 'Precise less-common vocabulary used accurately', 'Technical jargon in every sentence', 'Only formal sentence style'], c: 1, exp: 'Precision and appropriateness matter most.', diff: 'advanced', tag: 'band-descriptors' },
  { id: 'A005', q: "What does 'cohesion' refer to?", opts: ['Paragraph topic sentences', 'Sentence-level connection through linkers and references', 'Formal vocabulary', 'Intro and conclusion presence'], c: 1, exp: 'Cohesion links ideas across and within sentences.', diff: 'advanced', tag: 'cohesion' },
];

export const SPEAKING_CUE_CARDS = [
  { id: 'SC001', topic: 'A memorable journey', prompt: 'Describe a memorable journey you have taken.', points: ['Where you went', 'How you travelled', 'Who you went with', 'Why it was memorable'], part: 2 },
  { id: 'SC002', topic: 'A person who inspired you', prompt: 'Describe a person who influenced your life.', points: ['Who this person is', 'How you met them', 'What they did', 'Why they inspired you'], part: 2 },
  { id: 'SC003', topic: 'A skill you want to learn', prompt: 'Describe a skill you would like to learn in the future.', points: ['What the skill is', 'Why you want it', 'How you would learn it', 'How it would help'], part: 2 },
  { id: 'SC004', topic: 'Technology you use', prompt: 'Describe a piece of technology you use frequently.', points: ['What it is', 'When you started using it', 'How you use it', 'Why it is important'], part: 2 },
  { id: 'SC005', topic: 'A happy childhood memory', prompt: 'Describe a happy memory from your childhood.', points: ['What happened', 'When and where', 'Who was involved', 'Why it is memorable'], part: 2 },
];

export const WRITING_PROMPTS = [
  { id: 'WP001', type: 'Task 2 - Discussion', prompt: 'Some people argue rapid technological advances reduce workforce dependency, while others disagree. Discuss both views and give your opinion.', criteria: ['Task Response', 'Coherence and Cohesion', 'Lexical Resource', 'Grammatical Range and Accuracy'], wordTarget: 250, timeMin: 40 },
  { id: 'WP002', type: 'Task 2 - Agree/Disagree', prompt: 'Governments should invest more in public transportation than in new roads. To what extent do you agree or disagree?', criteria: ['Task Response', 'Coherence and Cohesion', 'Lexical Resource', 'Grammatical Range and Accuracy'], wordTarget: 250, timeMin: 40 },
  { id: 'WP003', type: 'Task 2 - Problem/Solution', prompt: 'The number of people choosing to live alone has increased. What are the reasons and problems?', criteria: ['Task Response', 'Coherence and Cohesion', 'Lexical Resource', 'Grammatical Range and Accuracy'], wordTarget: 250, timeMin: 40 },
  { id: 'WP004', type: 'Task 1 - Line Graph', prompt: 'The graph shows internet access between 2000 and 2020. Summarise the main features.', criteria: ['Task Achievement', 'Coherence and Cohesion', 'Lexical Resource', 'Grammatical Range and Accuracy'], wordTarget: 150, timeMin: 20 },
  { id: 'WP005', type: 'Task 1 - Process Diagram', prompt: 'The diagram shows how solar panels generate electricity. Summarise the process.', criteria: ['Task Achievement', 'Coherence and Cohesion', 'Lexical Resource', 'Grammatical Range and Accuracy'], wordTarget: 150, timeMin: 20 },
];

export const QUESTION_BANK = {
  grammar: GRAMMAR_QUESTIONS,
  vocabulary: VOCAB_QUESTIONS,
  reading: READING_QUESTIONS,
  listening: LISTENING_QUESTIONS,
  writing: WRITING_QUESTIONS,
  speaking: SPEAKING_QUESTIONS,
  test_knowledge: TEST_KNOWLEDGE_QUESTIONS,
  advanced: ADVANCED_QUESTIONS,
};

export const ALL_QUESTIONS = [
  ...GRAMMAR_QUESTIONS,
  ...VOCAB_QUESTIONS,
  ...READING_QUESTIONS,
  ...LISTENING_QUESTIONS,
  ...WRITING_QUESTIONS,
  ...SPEAKING_QUESTIONS,
  ...TEST_KNOWLEDGE_QUESTIONS,
  ...ADVANCED_QUESTIONS,
];

export const CATEGORIES = [
  { id: 'grammar', label: 'Grammar', icon: '📝', color: '#146c72', count: GRAMMAR_QUESTIONS.length },
  { id: 'vocabulary', label: 'Vocabulary', icon: '📚', color: '#6b46c1', count: VOCAB_QUESTIONS.length },
  { id: 'reading', label: 'Reading', icon: '📖', color: '#b7791f', count: READING_QUESTIONS.length },
  { id: 'listening', label: 'Listening', icon: '🎧', color: '#2f855a', count: LISTENING_QUESTIONS.length },
  { id: 'writing', label: 'Writing', icon: '✍️', color: '#2b6cb0', count: WRITING_QUESTIONS.length },
  { id: 'speaking', label: 'Speaking', icon: '🎙️', color: '#c53030', count: SPEAKING_QUESTIONS.length },
  { id: 'test_knowledge', label: 'Test Knowledge', icon: '🏆', color: '#d69429', count: TEST_KNOWLEDGE_QUESTIONS.length },
  { id: 'advanced', label: 'Band 7+ Focus', icon: '⭐', color: '#0f4c5c', count: ADVANCED_QUESTIONS.length },
];

export function getQuestions(category, count = 10, difficulty = null) {
  const pool = QUESTION_BANK[category] || ALL_QUESTIONS;
  const filtered = difficulty ? pool.filter((q) => q.diff === difficulty) : pool;
  const shuffled = [...filtered].sort(() => Math.random() - 0.5);
  return shuffled.slice(0, Math.min(count, shuffled.length));
}

export function getMixedQuiz(count = 15) {
  const result = [];
  for (const cat of Object.keys(QUESTION_BANK)) {
    const pool = QUESTION_BANK[cat];
    if (pool.length > 0) result.push(pool[Math.floor(Math.random() * pool.length)]);
    if (result.length >= count) break;
  }
  if (result.length < count) {
    const extras = [...ALL_QUESTIONS]
      .filter((q) => !result.find((r) => r.id === q.id))
      .sort(() => Math.random() - 0.5)
      .slice(0, count - result.length);
    result.push(...extras);
  }
  return result.sort(() => Math.random() - 0.5);
}

export function getAdaptiveQuestions(weakAreas = [], count = 10) {
  const priority = [];
  const rest = [];
  for (const q of ALL_QUESTIONS) {
    const matches = weakAreas.some((area) =>
      q.tag?.includes(area.toLowerCase()) || q.id.startsWith(area[0]?.toUpperCase())
    );
    (matches ? priority : rest).push(q);
  }
  const shuffledPriority = priority.sort(() => Math.random() - 0.5);
  const shuffledRest = rest.sort(() => Math.random() - 0.5);
  return [...shuffledPriority, ...shuffledRest].slice(0, count);
}

export const TOTAL_QUESTIONS = ALL_QUESTIONS.length;
