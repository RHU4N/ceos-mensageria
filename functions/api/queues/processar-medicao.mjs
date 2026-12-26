// Consumidor privado: o gatilho em vercel.json impede acesso público.
import queue from '../../src/vercel/queue.js';

export const POST = queue.consumer;
