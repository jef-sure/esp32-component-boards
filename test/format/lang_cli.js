// Every text of the page and of the catalog's questions has a translation in each language of editor/lang/.
'use strict';
const fs = require('fs');
const path = require('path');
const EDITOR = path.join(__dirname, '../../editor');
const { LANGUAGES, translate } = require(path.join(EDITOR, 'lang.js'));
global.LANGUAGES = LANGUAGES;
for (const name of fs.readdirSync(path.join(EDITOR, 'lang'))) require(path.join(EDITOR, 'lang', name));

const CATALOG = path.join(__dirname, '../../catalog');
const texts = new Set();
for (const file of ['solver.js', 'app.js']) {
    const source = fs.readFileSync(path.join(EDITOR, file), 'utf8').replace(/translate\(store\.language, /g, 't(');
    for (const call of source.matchAll(/\bt\(((?:[^()]|\([^()]*\))*)/g)) {
        for (const quoted of call[1].matchAll(/(['"])((?:(?!\1).)+)\1/g)) if (/[a-z] |^[a-z]+$|\{0\}/.test(quoted[2])) texts.add(quoted[2]);
    }
}
for (const name of ['the size of the display is not in the data', 'the reading distance is not in the data', 'the standards are not in the data', 'the depths of color its driver takes are not in the data', 'its swing is not in the data', 'top edge', 'bottom edge', 'left edge', 'right edge']) texts.add(name);
for (const question of JSON.parse(fs.readFileSync(path.join(CATALOG, 'questions.json'))).questions) {
    texts.add(question.text);
    // a choice of digits or of one letter, as a depth of color or a side, reads the same in every language
    for (const choice of question.choices || []) if (/[a-z]{2}/i.test(choice.text)) texts.add(choice.text);
}
const read = (file) => JSON.parse(fs.readFileSync(file));
for (const group of read(path.join(CATALOG, 'roles.json')).groups) {
    texts.add(group.text);
    for (const role of group.roles) {
        texts.add(role.text);
        for (const variant of role.variants || []) texts.add(variant.text);
    }
}
for (const name of fs.readdirSync(path.join(CATALOG, 'modules'))) {
    for (const text of read(path.join(CATALOG, 'modules', name, 'module.json')).do ?? []) texts.add(text);
}
const skip = new Set(['question.text', 'choice.text', 'create']);
let missing = 0;
for (const [code, language] of Object.entries(LANGUAGES)) {
    if (code === 'en') continue;
    for (const text of texts) {
        if (!skip.has(text) && !(text in language.texts)) {
            console.log(`${code}: no translation: ${text}`);
            missing += 1;
        }
    }
}
// a page in a language names a button or a field of the editor as the editor in that language shows it: a text of the
// editor quoted in English there is not on the screen of its reader. Quoted is «…», or `…` and *…* of several words: a
// word alone as code is a name of the data, as `select` or `none`
const ROOT = path.join(__dirname, '../..');
let quoted = 0;
for (const [code, language] of Object.entries(LANGUAGES)) {
    if (code === 'en') continue;
    const dir = path.join(ROOT, 'docs', code);
    const pages = [...(fs.existsSync(dir) ? fs.readdirSync(dir).filter((name) => name.endsWith('.md')).map((name) => `docs/${code}/${name}`) : []), `README.${code}.md`].filter((page) => fs.existsSync(path.join(ROOT, page)));
    for (const page of pages) {
        fs.readFileSync(path.join(ROOT, page), 'utf8').split('\n').forEach((line, at) => {
            for (const [whole, ...parts] of line.matchAll(/«([^»]+)»|`([^`]+ [^`]+)`|\*([^*]+ [^*]+)\*/g)) {
                const text = parts.find((part) => part !== undefined);
                if (text in language.texts && language.texts[text] !== text) {
                    console.log(`${page}:${at + 1}: ${whole} is «${language.texts[text]}» in the editor`);
                    quoted += 1;
                }
            }
        });
    }
}
console.log(`languages: ${Object.keys(LANGUAGES).length}, ${texts.size} texts, ${missing} missing, ${quoted} quoted in English`);
process.exit(missing || quoted ? 1 : 0);
