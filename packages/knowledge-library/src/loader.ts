import actionsData from "../data/actions/definitions.json";
import enDict from "../data/dictionaries/en.json";
import teDict from "../data/dictionaries/te.json";
import environmentsData from "../data/environments/catalog.json";
import manifestData from "../data/manifest.json";
import objectsData from "../data/objects/catalog.json";
import rulesData from "../data/rules/science_math.json";
import conceptsData from "../data/subjects/concepts.json";
import enSynonyms from "../data/synonyms/en.json";
import teSynonyms from "../data/synonyms/te.json";
import templatesData from "../data/templates/scenes.json";
import type {
  ActionDefinition,
  ConceptDefinition,
  EnvironmentDefinition,
  EnvironmentId,
  KnowledgeManifest,
  LanguageDictionary,
  ObjectCatalogEntry,
  SceneTemplateDefinition,
  ScienceMathRules,
  SupportedLanguage,
} from "./types";

export const KNOWLEDGE_MANIFEST = manifestData as KnowledgeManifest;
export const LANGUAGE_DICTIONARIES: Record<"en" | "te", LanguageDictionary> = {
  en: enDict as unknown as LanguageDictionary,
  te: teDict as unknown as LanguageDictionary,
};
export const SYNONYM_MAPS: Record<"en" | "te", Record<string, string>> = {
  en: enSynonyms as Record<string, string>,
  te: teSynonyms as Record<string, string>,
};
export const OBJECT_CATALOG = objectsData as ObjectCatalogEntry[];
export const ENVIRONMENT_CATALOG = environmentsData as EnvironmentDefinition[];
export const CONCEPT_CATALOG = conceptsData as ConceptDefinition[];
export const ACTION_CATALOG = actionsData as ActionDefinition[];
export const SCENE_TEMPLATES = templatesData as SceneTemplateDefinition[];
export const SCIENCE_MATH_RULES = rulesData as ScienceMathRules;

const objectById = new Map<string, ObjectCatalogEntry>(OBJECT_CATALOG.map((item) => [item.id, item]));
const envById = new Map<EnvironmentId, EnvironmentDefinition>(ENVIRONMENT_CATALOG.map((e) => [e.id, e]));
const conceptById = new Map<string, ConceptDefinition>(CONCEPT_CATALOG.map((c) => [c.id, c]));

export function getObjectEntry(id: string): ObjectCatalogEntry | undefined {
  return objectById.get(id);
}

export function getEnvironment(id: EnvironmentId): EnvironmentDefinition {
  return envById.get(id) ?? envById.get("clean_math") ?? ENVIRONMENT_CATALOG[0]!;
}

export function getConcept(id: string): ConceptDefinition | undefined {
  return conceptById.get(id);
}

export function resolveSynonym(term: string, lang: SupportedLanguage = "en"): string {
  const key = term.trim().toLowerCase();
  if (lang === "te") {
    return SYNONYM_MAPS.te[key] ?? SYNONYM_MAPS.en[key] ?? key;
  }
  return SYNONYM_MAPS.en[key] ?? SYNONYM_MAPS.te[key] ?? key;
}

export function detectLanguageFromText(text: string): SupportedLanguage {
  let teluguCount = 0;
  let devanagariCount = 0;
  for (const ch of text) {
    const code = ch.codePointAt(0) ?? 0;
    if (code >= 0x0c00 && code <= 0x0c7f) teluguCount += 1;
    else if (code >= 0x0900 && code <= 0x097f) devanagariCount += 1;
  }
  if (teluguCount >= 2) return "te";
  if (devanagariCount >= 2) return "hi";
  return "en";
}

export function getDictionary(lang: SupportedLanguage): LanguageDictionary {
  return lang === "te" ? LANGUAGE_DICTIONARIES.te : LANGUAGE_DICTIONARIES.en;
}
