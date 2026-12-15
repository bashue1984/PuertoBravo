# Physical grocery checkout while possessing an NPC

An ordinary controlled NPC can walk to a physical grocery shelf, press Enter to add units to an unpaid order, then walk to the counter and pay from its own wallet. L lists the shelf, counter and exit positions. The real cashier must still be present and available. Core-member supervision remains autonomous and does not grant manual shopping.

The goods are the native grocery products, using the existing local prices, daily availability, capacity and expiration dates. A registered business uses its existing service stock and till. A multi-product order prepares every stock, till, receipt and lot change before committing once. A price, stock, business-mode, body, possession generation, cashier, scene or menu change invalidates the pending confirmation. Another real customer can buy the last unit first; the controlled body is never charged for a partial basket.

Purchases use the actual body's finite wallet and carried-lot list inside its existing pocket. They do not charge the source player's wallet, change the source player's food or hunger, award source-player shopping statistics, or borrow player capacity cheats. The native actor snapshot, vehicle driver snapshot and possession save already serialize that pocket. There is no separate body or inventory copy.

M includes **Groceries carried by this body**, showing the native lot names and expiration dates. Press Enter on a suitable food or drink to consume one serving. Hunger, thirst and activity relief apply to this person. Expired or altered food, unfamiliar products, toiletries and ingredients requiring cooking stay in the bag. Cooking remains unavailable.

Unpaid orders disappear on cancellation, leaving the scene or saving. Paid lots retain their exact quantities, expiry and business provenance through a fresh save. Legal and criminal lots do not merge when their provenance differs. Unknown mod lots remain owned and unchanged. Ordinary possession release or death transfers valid lots once under the existing finite-inventory settlement; core-owned belongings remain protected.

## Implementation boundaries

- compra_actor owns the explicit customer context, quote validation and atomic host transaction.
- inventario_lotes validates and merges native lots without rewriting unknown mod data. The lots reside in tr_bolsillo.compra_lotes, not a second actor ledger.
- interior_compra retains its player checkout and routes only a verified ordinary host to the host transaction. The automatic needs-customer queue is unchanged.
- ComercioLocal._almacen and _anotar accept an optional staged data dictionary. Existing callers retain their default live-ledger behavior.
- Compra._meter compares procedencia_negocio before merging otherwise identical lots. The business API is negocio_legalidad.firma/procedencia, supplied by the independent business-mode work.
- The shared M menu includes the shopping, bicycle and aircraft actions.

## Acceptance

pruebas/test_posesion_compras.py exercises physical walking and real Enter/M menus, unpaid cancellation, finite body funds/capacity, stale contexts, mixed finite stock and another native customer's last-unit purchase. It checks failed second-line preparation, untouched source resources, unknown mod lots, expiration, provenance separation, fresh native save/load and one-time release/death settlement. Existing interior, counter, commerce, grocery, possession and inventory suites remain required.

Deliberate regression controls:

- python herramientas/comprobar_posesion_compras.py --control recibo
- python herramientas/comprobar_posesion_compras.py --control custodia
- python herramientas/comprobar_posesion_compras.py --control preparacion
- python herramientas/comprobar_posesion_compras.py --control transferencia
- python herramientas/comprobar_posesion_compras.py --control procedencia

These are authored checks; native execution belongs to the combined integration gate.

## Shared manual and changelog text

English: An ordinary possessed body can now buy groceries at physical shelves and counters using its own money. Goods stay in that body's finite inventory with their expiration dates; M shows the carried lots. The spirit's money, food and shopping statistics stay separate. Pending orders are rechecked before payment, and ordinary release or death transfers actual valid lots only once. Press Enter on suitable food or drink to consume one serving.

Spanish: Un cuerpo ordinario poseído puede comprar en las estanterías y el mostrador físicos con su propio dinero. Conserva los lotes y su caducidad en su inventario finito; M permite consultarlos. El dinero, la comida y las estadísticas de compras del espíritu permanecen separados. La caja vuelve a validar el pedido antes de cobrar; al liberar el cuerpo o morir, los lotes válidos reales se transfieren una sola vez. Pulsa Intro sobre un alimento o bebida aptos para tomar una unidad.

Chinese: 被附身的普通身体可以在实体货架和柜台使用自己的钱购买食品。商品保留在该身体容量有限的物品栏中，并保存保质期；按 M 可查看这些批次。灵体的钱、食品和购物统计保持独立。付款前会重新核验订单；普通附身结束或身体死亡时，有效的实际商品只转移一次。选中可直接食用的食品或饮品并按回车键，即可让被附身的人食用一份。
