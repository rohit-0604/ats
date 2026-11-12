import { g as getRouterParam, H as HttpException, s as setResponseStatus } from '../../../../index.mjs';
import { u as usePrisma } from '../../../_/jwt-secret.mjs';
import { d as definePrivateEventHandler } from '../../../_/auth-event-handler.mjs';
import 'node:events';
import 'node:buffer';
import 'node:fs';
import 'node:path';
import 'node:crypto';
import 'node:url';
import '@prisma/adapter-libsql';
import '@prisma/client/runtime/client';
import 'jsonwebtoken';

const index_delete = definePrivateEventHandler(async (event, { auth }) => {
  const slug = getRouterParam(event, "slug");
  const existingArticle = await usePrisma().article.findFirst({
    where: {
      slug
    },
    select: {
      author: {
        select: {
          id: true,
          username: true
        }
      }
    }
  });
  if (!existingArticle) {
    throw new HttpException(404, { errors: { article: ["not found"] } });
  }
  if (false && existingArticle.author.id !== auth.id) {
    throw new HttpException(403, { errors: { article: ["forbidden"] } });
  }
  await usePrisma().article.delete({
    where: {
      slug
    }
  });
  setResponseStatus(event, 204);
  return null;
});

export { index_delete as default };
//# sourceMappingURL=index.delete.mjs.map
