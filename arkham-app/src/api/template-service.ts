import { httpClient } from './http-client';
import type { TemplateCard } from '@/config/cardTemplates';

export interface TemplateSummary {
  id: string;
  name: string;
  type: string;
  version: string;
  revision: string;
}

export interface SavedTemplate extends TemplateSummary {
  card: TemplateCard;
}

const url = '/api/card-templates';

export const TemplateService = {
  async list() {
    return (await httpClient.get<{items: TemplateSummary[]; errors: string[]}>(url)).data.data!;
  },
  async read(id: string) {
    return (await httpClient.get<SavedTemplate>(url + '/' + id)).data.data!;
  },
  async save(name: string, card: TemplateCard, original?: TemplateSummary) {
    const data = { name, card, revision: original?.revision };
    const response = original
      ? await httpClient.put<TemplateSummary>(url + '/' + original.id, data)
      : await httpClient.post<TemplateSummary>(url, data);
    return response.data.data!;
  },
  async remove(item: TemplateSummary) {
    await httpClient.delete(url + '/' + item.id, { params: { revision: item.revision } });
  }
};
